# 🖥️ tui.py: The Kid-Friendly Terminal Control Panel!
#
# This file creates the colorful terminal screen where you can:
#   1. Pick one of our 4 Operating Modes
#   2. Change and save machine settings (angles, timings, sound, Detective clues)
#   3. Watch the sorting machine work LIVE (with flashing colored lights + beeps
#      in Pretend Buckets modes, or a live servo slider in Real Buckets modes!)
#   4. Launch the Raspberry Pi Parts Tester right from the menu

from collections import deque
import os
import select
import sys
import threading
import time

try:
    import termios
    import tty
    HAS_TERMIOS = True
except ImportError:
    HAS_TERMIOS = False

from rich import box
from rich.align import Align
from rich.console import Console, Group
from rich.live import Live
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table
from rich.text import Text

import main as boss
from motors_and_sensors import real_wait_for_shape
import pi_parts_test
from settings import (
    FIELD_LIMITS,
    MODES,
    MachineSettings,
    reset_settings,
    save_settings,
)

PIPELINE_STAGES = [
    ("waiting", "🔦 Sensor"),
    ("camera", "📸 Camera"),
    ("detective", "🕵️ Detective"),
    ("voter", "🗳️ Voter"),
    ("buckets", "🦷 Buckets"),
    ("dropping", "⏱️ Drop"),
    ("home", "🏠 Home"),
]

SHAPE_STYLES = {
    "cube": ("🧊", "bold cyan"),
    "sphere": ("⚽", "bold green"),
    "pyramid": ("🔺", "bold yellow"),
    "recycle": ("♻️", "bold magenta"),
    "unknown": ("❓", "bold magenta"),
    "nothing": ("⚪", "dim"),
}


class DashboardState:
    """Thread-safe snapshot of everything happening on the sorting machine."""

    def __init__(self, cfg: MachineSettings):
        self.lock = threading.Lock()
        self.cfg = cfg
        self.status = "STARTING"
        self.stage = "starting"
        self.status_message = "Waking up the sorting machine..."
        self.error_message = None

        self.photo_names = []
        self.votes = []
        self.winner = None

        self.current_angle = cfg.recycle_angle
        self.current_bucket = "Recycle"
        self.flash_signal = None
        self.flash_until = 0.0

        self.sorted_count = {"cube": 0, "sphere": 0, "pyramid": 0, "recycle": 0}
        self.logs = deque(maxlen=8)

    def add_log(self, message: str):
        stamp = time.strftime("%H:%M:%S")
        self.logs.append(f"[dim]{stamp}[/dim]  {message}")

    def handle_event(self, stage: str, message: str, data: dict):
        with self.lock:
            self.stage = stage
            self.status_message = message
            self.add_log(message)

            if stage == "waiting":
                self.status = "WAITING"
            elif stage == "error":
                self.status = "ERROR"
                self.error_message = message
            elif stage not in ("stopped",):
                self.status = "RUNNING"

            if "photo_names" in data:
                self.photo_names = list(data["photo_names"])
            if "votes" in data:
                self.votes = list(data["votes"])
            if "winner" in data:
                self.winner = data["winner"]
            if "angle" in data:
                self.current_angle = data["angle"]
            if "bucket" in data:
                self.current_bucket = data["bucket"]
            if data.get("flash") and "signal" in data:
                self.flash_signal = data["signal"]
                self.flash_until = time.monotonic() + 1.8
            if "sorted_count" in data:
                self.sorted_count = dict(data["sorted_count"])

    def reset_scoreboard(self):
        with self.lock:
            self.sorted_count = {"cube": 0, "sphere": 0, "pyramid": 0, "recycle": 0}
            self.add_log("🧹 Scoreboard reset to zero!")

    def snapshot(self):
        with self.lock:
            return {
                "status": self.status,
                "stage": self.stage,
                "status_message": self.status_message,
                "error_message": self.error_message,
                "photo_names": list(self.photo_names),
                "votes": list(self.votes),
                "winner": self.winner,
                "current_angle": self.current_angle,
                "current_bucket": self.current_bucket,
                "flash_signal": self.flash_signal,
                "flash_until": self.flash_until,
                "sorted_count": dict(self.sorted_count),
                "logs": list(self.logs),
                "sound_enabled": self.cfg.sound_enabled,
            }


def _render_servo_track(angle: int, width: int = 33) -> Text:
    """Draw a visual rack-and-pinion slider from -90° (left) to +90° (right)."""
    clamped = max(-90, min(90, int(angle)))
    pos = round(((clamped + 90) / 180) * (width - 1))
    mid = width // 2

    chars = []
    for idx in range(width):
        if idx == pos:
            chars.append("●")
        elif idx == mid:
            chars.append("┼")
        else:
            chars.append("─")

    track = Text()
    track.append("-90° ◀ ", style="dim")
    for idx, ch in enumerate(chars):
        if idx == pos:
            track.append(ch, style="bold bright_cyan")
        elif idx == mid:
            track.append(ch, style="yellow")
        else:
            track.append(ch, style="dim")
    track.append(" ▶ +90°", style="dim")
    return track


def _render_pipeline_strip(active_stage: str) -> Panel:
    strip = Text(justify="center")
    for idx, (stage_key, label) in enumerate(PIPELINE_STAGES):
        if idx > 0:
            strip.append("  ➜  ", style="dim")
        if stage_key == active_stage:
            strip.append(f" {label} ", style="bold black on bright_green")
        else:
            strip.append(label, style="dim")
    return Panel(
        Align.center(strip),
        title="🔄 Machine Pipeline",
        border_style="bright_blue",
        box=box.ROUNDED,
        padding=(0, 1),
    )


def _render_signal_or_servo_panel(cfg: MachineSettings, snap: dict, now: float) -> Panel:
    """Render either the Flashing Color Light (Pretend modes) or Servo Track (Real modes)."""
    if not cfg.use_real_parts:
        # 💡 Pretend Buckets: Flashing colored light box!
        is_flashing = snap["flash_signal"] is not None and now < snap["flash_until"]
        if is_flashing:
            signal = snap["flash_signal"]
            pulse_on = int((snap["flash_until"] - now) * 6) % 2 == 0
            color = signal["color"]
            beep_note = (
                f"🔔 {signal['beeps']} beep{'s' if signal['beeps'] != 1 else ''}"
                if snap["sound_enabled"]
                else "🔇 muted"
            )
            if pulse_on:
                banner_style = f"bold black on bright_{color}"
                border_style = f"bright_{color}"
                bulb = "✨💡✨"
            else:
                banner_style = f"bold bright_{color}"
                border_style = color
                bulb = "  💡  "

            content = Group(
                Align.center(Text(f"{bulb}  {signal['emoji']} {signal['label']}  {bulb}", style=banner_style)),
                Align.center(Text(f"Pretend angle: {snap['current_angle']}°   |   {beep_note}", style="bold")),
            )
            return Panel(
                content,
                title="💡 Pretend Bucket Light",
                border_style=border_style,
                box=box.DOUBLE,
                padding=(1, 1),
            )

        sound_label = "🔔 Sound ON" if snap["sound_enabled"] else "🔇 Sound OFF"
        idle_text = Group(
            Align.center(Text("⚪ Light ready — waiting for the next shape!", style="dim")),
            Align.center(Text(f"Home: {cfg.recycle_angle}° (Recycle)   |   {sound_label}", style="dim")),
        )
        return Panel(
            idle_text,
            title="💡 Pretend Bucket Light",
            border_style="blue",
            box=box.ROUNDED,
            padding=(1, 1),
        )

    # 🍓 Real Buckets: Visual rack-and-pinion servo slider!
    bucket_name = snap["current_bucket"]
    angle = snap["current_angle"]
    emoji, style = SHAPE_STYLES.get(bucket_name.lower(), ("🦷", "bold white"))
    content = Group(
        Align.center(Text(f"{emoji} Active Bucket: {bucket_name} ({angle}°)", style=style)),
        Align.center(_render_servo_track(angle)),
    )
    return Panel(
        content,
        title="🦷 Real Servo Bucket Slider",
        border_style="green",
        box=box.ROUNDED,
        padding=(1, 1),
    )


def render_dashboard(cfg: MachineSettings, state: DashboardState) -> Group:
    """Build the full Live Dashboard renderable for Rich."""
    snap = state.snapshot()
    now = time.monotonic()
    mode = cfg.mode_info

    # 1. Header bar
    status_badge_style = {
        "RUNNING": "bold black on bright_green",
        "WAITING": "bold black on bright_cyan",
        "STARTING": "bold black on yellow",
        "ERROR": "bold white on red",
    }.get(snap["status"], "bold white on blue")

    header_grid = Table.grid(expand=True)
    header_grid.add_column(justify="left", ratio=2)
    header_grid.add_column(justify="center", ratio=2)
    header_grid.add_column(justify="right", ratio=1)
    header_grid.add_row(
        Text("🤖 REALPI SHAPE SORTER", style="bold bright_white"),
        Text(f"{mode['emoji']} {mode['name']}  ({mode['camera_label']} + {mode['parts_label']})", style="bold cyan"),
        Text(f" {snap['status']} ", style=status_badge_style),
    )
    header_panel = Panel(header_grid, border_style="bright_blue", box=box.ROUNDED, padding=(0, 1))

    # 2. Pipeline progress strip
    pipeline_panel = _render_pipeline_strip(snap["stage"])

    # 3. Flashing light / Servo slider panel
    signal_panel = _render_signal_or_servo_panel(cfg, snap, now)

    # 4. Middle split: Latest Shape Details + Scoreboard
    middle_grid = Table.grid(expand=True, padding=(0, 1))
    middle_grid.add_column(ratio=3)
    middle_grid.add_column(ratio=2)

    # Left: Latest shape, votes & winner
    detail_table = Table.grid(padding=(0, 1))
    detail_table.add_column(style="bold", width=12)
    detail_table.add_column()

    photos_str = ", ".join(snap["photo_names"]) if snap["photo_names"] else "—"
    detail_table.add_row("📸 Photos:", photos_str)

    if snap["votes"]:
        vote_text = Text()
        for idx, vote in enumerate(snap["votes"]):
            if idx > 0:
                vote_text.append("  ")
            v_emoji, v_style = SHAPE_STYLES.get(vote, ("❓", "white"))
            vote_text.append(f"[{v_emoji} {vote}]", style=v_style)
        detail_table.add_row("🕵️ Votes:", vote_text)
    else:
        detail_table.add_row("🕵️ Votes:", Text("—", style="dim"))

    if snap["winner"]:
        w_emoji, w_style = SHAPE_STYLES.get(snap["winner"], ("♻️", "bold magenta"))
        detail_table.add_row("🗳️ Winner:", Text(f"{w_emoji} {snap['winner'].upper()}!", style=w_style))
    else:
        detail_table.add_row("🗳️ Winner:", Text("—", style="dim"))

    detail_table.add_row("💬 Now:", Text(snap["status_message"], style="white"))

    details_panel = Panel(
        detail_table,
        title="🕵️ Latest Shape",
        border_style="cyan",
        box=box.ROUNDED,
    )

    # Right: Scoreboard
    counts = snap["sorted_count"]
    total = sum(counts.values())
    score_table = Table(box=box.SIMPLE, show_header=False, expand=True, padding=(0, 1))
    score_table.add_column("Bucket", style="bold")
    score_table.add_column("Count", justify="right", style="bold bright_white")
    score_table.add_row("🧊 Cubes", str(counts["cube"]))
    score_table.add_row("⚽ Spheres", str(counts["sphere"]))
    score_table.add_row("🔺 Pyramids", str(counts["pyramid"]))
    score_table.add_row("♻️ Recycled", str(counts["recycle"]))
    score_table.add_row("⭐ Total", str(total))

    score_panel = Panel(
        score_table,
        title="📊 Scoreboard",
        border_style="yellow",
        box=box.ROUNDED,
    )

    middle_grid.add_row(details_panel, score_panel)

    # 5. Live activity log
    log_lines = snap["logs"] if snap["logs"] else ["[dim]Waiting to start...[/dim]"]
    log_panel = Panel(
        "\n".join(log_lines),
        title="📜 Live Activity Log",
        border_style="dim",
        box=box.ROUNDED,
    )

    # 6. Controls bar
    controls = Text(justify="center")
    if not cfg.use_real_parts:
        controls.append("[Space / Enter]", style="bold bright_green")
        controls.append(" Send Next Shape   ", style="white")
    elif not cfg.use_real_camera:
        controls.append("[Space / Enter]", style="bold bright_green")
        controls.append(" Manual Test Shape (or wave at sensor!)   ", style="white")
    else:
        controls.append("🔦 Watching break-beam sensor   ", style="bold cyan")

    if not cfg.use_real_parts:
        controls.append("[M]", style="bold yellow")
        controls.append(f" Sound ({'ON' if snap['sound_enabled'] else 'OFF'})   ", style="white")

    controls.append("[R]", style="bold cyan")
    controls.append(" Reset Score   ", style="white")
    controls.append("[Q]", style="bold red")
    controls.append(" Back to Menu", style="white")

    footer = Panel(Align.center(controls), border_style="dim", box=box.ROUNDED, padding=(0, 1))

    parts = [header_panel, pipeline_panel, signal_panel, middle_grid, log_panel]
    if snap["error_message"]:
        parts.append(
            Panel(
                Text(
                    f"{snap['error_message']}\nPress Q to return to the Main Menu and pick another mode.",
                    style="bold white",
                ),
                title="⚠️ Hardware Notice",
                border_style="red",
                box=box.HEAVY,
            )
        )
    parts.append(footer)
    return Group(*parts)


def _worker_loop(
    cfg: MachineSettings,
    state: DashboardState,
    stop_event: threading.Event,
    manual_trigger: threading.Event,
):
    """Background worker that runs the real sorting loop and feeds live events to the TUI."""
    sorted_count = {"cube": 0, "sphere": 0, "pyramid": 0, "recycle": 0}

    def on_event(stage, message, data):
        state.handle_event(stage, message, data)

    try:
        boss.setup_hardware(cfg, on_event=on_event)

        while not stop_event.is_set():
            # Keep local sorted_count synced if user pressed R to reset scoreboard
            with state.lock:
                sorted_count = dict(state.sorted_count)

            if cfg.use_real_parts:
                prompt_hint = (
                    "🔦 Waiting for beam break (or press Space to test buckets)..."
                    if not cfg.use_real_camera
                    else "🔦 Waiting for a shape to break the beam..."
                )
                on_event("waiting", prompt_hint, {})
                allow_manual = manual_trigger if not cfg.use_real_camera else None
                got_shape = real_wait_for_shape(
                    stop_event=stop_event,
                    manual_trigger=allow_manual,
                    silent=True,
                )
            else:
                on_event("waiting", "🔦 Ready! Press Space or Enter to send a shape!", {})
                got_shape = False
                while not stop_event.is_set():
                    if manual_trigger.wait(timeout=0.05):
                        manual_trigger.clear()
                        got_shape = True
                        break

            if not got_shape or stop_event.is_set():
                break

            trigger_time = time.monotonic()
            boss.run_one_cycle(
                cfg,
                sorted_count,
                on_event=on_event,
                stop_event=stop_event,
                trigger_time=trigger_time,
            )

    except Exception as exc:
        mode = cfg.mode_info
        tip = ""
        if cfg.use_real_camera or cfg.use_real_parts:
            tip = " (Tip: If you're on a laptop, switch to Mode 1: Full Practice!)"
        on_event("error", f"⚠️ Problem in {mode['name']}: {exc}{tip}", {})
    finally:
        # Always clean up any hardware that started, even if setup failed partway
        boss.teardown_hardware(cfg)


def _read_single_key(timeout: float = 0.08):
    """Non-blocking single-key reader for Linux/macOS terminals.

    Ignores multi-byte escape sequences (like arrow keys) so bumping an arrow
    key does not accidentally exit the live dashboard.
    """
    if not HAS_TERMIOS or not sys.stdin.isatty():
        time.sleep(timeout)
        return None
    fd = sys.stdin.fileno()
    ready, _, _ = select.select([fd], [], [], timeout)
    if not ready:
        return None
    try:
        key = os.read(fd, 1).decode("utf-8", errors="ignore")
    except OSError:
        return None

    if key == "\x1b":
        extra_ready, _, _ = select.select([fd], [], [], 0.02)
        if extra_ready:
            while extra_ready:
                try:
                    os.read(fd, 1)
                except OSError:
                    break
                extra_ready, _, _ = select.select([fd], [], [], 0.005)
            return None
    return key


def run_live_dashboard(console: Console, cfg: MachineSettings):
    """Launch the live updating sorting dashboard until the user presses Q or Ctrl+C."""
    state = DashboardState(cfg)
    stop_event = threading.Event()
    manual_trigger = threading.Event()

    worker = threading.Thread(
        target=_worker_loop,
        args=(cfg, state, stop_event, manual_trigger),
        daemon=True,
    )
    worker.start()

    old_term_settings = None
    fd = sys.stdin.fileno() if HAS_TERMIOS and sys.stdin.isatty() else None

    try:
        if fd is not None:
            old_term_settings = termios.tcgetattr(fd)
            tty.setcbreak(fd)

        with Live(
            render_dashboard(cfg, state),
            console=console,
            refresh_per_second=12,
            screen=True,
        ) as live:
            while not stop_event.is_set():
                live.update(render_dashboard(cfg, state))
                key = _read_single_key(timeout=0.08)
                if key is None:
                    continue

                if key in ("q", "Q", "\x1b", "\x03"):  # Q, Esc, Ctrl+C
                    stop_event.set()
                    break
                elif key in (" ", "\r", "\n"):
                    manual_trigger.set()
                elif key in ("r", "R"):
                    state.reset_scoreboard()
                elif key in ("m", "M") and not cfg.use_real_parts:
                    cfg.sound_enabled = not cfg.sound_enabled
                    save_settings(cfg)
                    label = "🔔 Sound turned ON!" if cfg.sound_enabled else "🔇 Sound muted!"
                    with state.lock:
                        state.add_log(label)
    except KeyboardInterrupt:
        stop_event.set()
    finally:
        stop_event.set()
        if fd is not None and old_term_settings is not None:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_term_settings)
        worker.join(timeout=2.0)


# ===================================================================
# ⚙️ SETTINGS EDITOR SCREENS
# ===================================================================
def _prompt_and_save_number(console: Console, cfg: MachineSettings, field_name: str):
    min_val, max_val, cast_type, label = FIELD_LIMITS[field_name]
    current = getattr(cfg, field_name)
    raw = Prompt.ask(
        f"Enter new [bold cyan]{label}[/bold cyan] ({min_val} to {max_val})",
        default=str(current),
    )
    try:
        cfg.set_value(field_name, raw)
        save_settings(cfg)
        console.print(f"[bold green]✅ Saved![/bold green] {label} is now [bold]{getattr(cfg, field_name)}[/bold].")
    except ValueError as exc:
        console.print(f"[bold red]⚠️ {exc}[/bold red]")
    time.sleep(0.8)


def show_mode_picker(console: Console, cfg: MachineSettings):
    console.clear()
    table = Table(
        title="🎮 Pick an Operating Mode (Test One Piece at a Time!)",
        box=box.ROUNDED,
        border_style="bright_blue",
        expand=True,
    )
    table.add_column("#", style="bold bright_yellow", width=4, justify="center")
    table.add_column("Mode", style="bold")
    table.add_column("Pictures")
    table.add_column("Buckets")
    table.add_column("What It Does")

    for mode in MODES:
        marker = " ⭐" if mode["number"] == cfg.mode_number else ""
        table.add_row(
            str(mode["number"]),
            f"{mode['emoji']} {mode['short_name']}{marker}",
            mode["camera_label"],
            mode["parts_label"],
            mode["description"],
        )

    console.print(table)
    choice = Prompt.ask(
        "\nPick mode [bold yellow]1, 2, 3, or 4[/bold yellow] (or [bold]B[/bold] to go back)",
        default=str(cfg.mode_number),
    ).strip().lower()

    if choice in ("1", "2", "3", "4"):
        cfg.set_mode(int(choice))
        save_settings(cfg)
        picked = cfg.mode_info
        console.print(f"\n[bold green]✅ Switched to {picked['emoji']} {picked['name']}![/bold green]")
        time.sleep(0.7)


def show_advanced_detective_settings(console: Console, cfg: MachineSettings):
    fields = [
        ("1", "smallest_shape", "Dust filter — ignore white blobs smaller than this many pixels"),
        ("2", "brightness_threshold", "Black & white cutoff (0 = Auto Otsu, or 1-254 manual)"),
        ("3", "straighten", "Outline straightening factor (bigger = fewer corners)"),
        ("4", "square_enough", "Max cube length/width ratio (1.0 = perfect square)"),
        ("5", "round_enough", "Min sphere roundness (1.0 = perfect circle)"),
        ("6", "fills_hoop", "Min hula-hoop fill ratio for spheres (1.0 = fills whole circle)"),
    ]

    while True:
        console.clear()
        table = Table(
            title="🕵️ Advanced Settings: Detective Clues",
            box=box.ROUNDED,
            border_style="magenta",
            expand=True,
        )
        table.add_column("#", style="bold yellow", width=4, justify="center")
        table.add_column("Setting", style="bold")
        table.add_column("Value", style="bold bright_cyan", justify="right")
        table.add_column("What It Does")

        for key, field_name, desc in fields:
            val = getattr(cfg, field_name)
            display_val = "Auto (Otsu)" if field_name == "brightness_threshold" and val == 0 else str(val)
            table.add_row(key, field_name, display_val, desc)

        console.print(table)
        console.print("[dim]Tip: Only tweak these if the Detective is mixing up shapes on the real camera![/dim]\n")
        choice = Prompt.ask(
            "Pick [bold yellow]1-6[/bold yellow] to change, or [bold]B[/bold] to go back",
            default="b",
        ).strip().lower()

        if choice in ("b", "0", "q"):
            return

        lookup = {k: fname for k, fname, _ in fields}
        if choice in lookup:
            _prompt_and_save_number(console, cfg, lookup[choice])


def show_settings_menu(console: Console, cfg: MachineSettings):
    while True:
        console.clear()
        mode = cfg.mode_info
        table = Table(
            title="⚙️ Machine Settings (Saved automatically to settings.json)",
            box=box.ROUNDED,
            border_style="cyan",
            expand=True,
        )
        table.add_column("Key", style="bold yellow", width=5, justify="center")
        table.add_column("Setting", style="bold")
        table.add_column("Current Value", style="bold bright_white")
        table.add_column("Notes", style="dim")

        table.add_row("1", "🎮 Operating Mode", f"{mode['emoji']} {mode['name']}", f"{mode['camera_label']} + {mode['parts_label']}")
        table.add_row("2", "🔔 Pretend Mode Sound", "ON (beeps enabled)" if cfg.sound_enabled else "OFF (muted)", "Turn off for a quiet room")
        table.add_row("3", "🧊 Cube Bucket Angle", f"{cfg.cube_angle}°", "-90° (left) to 90° (right)")
        table.add_row("4", "⚽ Sphere Bucket Angle", f"{cfg.sphere_angle}°", "-90° (left) to 90° (right)")
        table.add_row("5", "🔺 Pyramid Bucket Angle", f"{cfg.pyramid_angle}°", "-90° (left) to 90° (right)")
        table.add_row("6", "♻️ Recycle Home Angle", f"{cfg.recycle_angle}°", "Where buckets wait at home")
        table.add_row("7", "⏱️ Belt Travel Time", f"{cfg.travel_time} s", "Seconds from camera to bucket drop")
        table.add_row("8", "⏳ Bucket Hold Time", f"{cfg.bucket_hold_time} s", "Pause after drop before sliding home")
        table.add_row("9", "📸 Pictures Per Shape", str(cfg.pictures_per_shape), "3 is great for voting!")
        table.add_row("A", "🕵️ Detective Clues (Advanced)", "6 settings", "Threshold, roundness, squareness, dust size")
        table.add_row("R", "🔄 Reset All to Defaults", "—", "Restore original factory numbers")
        table.add_row("B", "⬅️ Back to Main Menu", "", "")

        console.print(table)
        choice = Prompt.ask("\nWhat would you like to change?", default="b").strip().lower()

        if choice == "1":
            show_mode_picker(console, cfg)
        elif choice == "2":
            cfg.sound_enabled = not cfg.sound_enabled
            save_settings(cfg)
            console.print(
                "[bold green]🔔 Sound is now ON![/bold green]"
                if cfg.sound_enabled
                else "[bold yellow]🔇 Sound is now OFF![/bold yellow]"
            )
            time.sleep(0.6)
        elif choice == "3":
            _prompt_and_save_number(console, cfg, "cube_angle")
        elif choice == "4":
            _prompt_and_save_number(console, cfg, "sphere_angle")
        elif choice == "5":
            _prompt_and_save_number(console, cfg, "pyramid_angle")
        elif choice == "6":
            _prompt_and_save_number(console, cfg, "recycle_angle")
        elif choice == "7":
            _prompt_and_save_number(console, cfg, "travel_time")
        elif choice == "8":
            _prompt_and_save_number(console, cfg, "bucket_hold_time")
        elif choice == "9":
            _prompt_and_save_number(console, cfg, "pictures_per_shape")
        elif choice == "a":
            show_advanced_detective_settings(console, cfg)
        elif choice == "r":
            if Confirm.ask("Reset EVERY setting back to the original defaults?", default=False):
                fresh = reset_settings()
                for field_name, val in fresh.to_dict().items():
                    setattr(cfg, field_name, val)
                console.print("[bold green]✅ All settings reset to defaults![/bold green]")
                time.sleep(0.8)
        elif choice in ("b", "0", "q"):
            return


# ===================================================================
# 🏠 MAIN MENU
# ===================================================================
def _render_main_menu(console: Console, cfg: MachineSettings):
    console.clear()
    mode = cfg.mode_info

    banner = Panel(
        Align.center(
            Group(
                Text("🤖 REALPI SHAPE-SORTING MACHINE 🤖", style="bold bright_white"),
                Text("Cubes 🧊  •  Spheres ⚽  •  Pyramids 🔺  •  Recycle ♻️", style="cyan"),
            )
        ),
        border_style="bright_blue",
        box=box.DOUBLE,
        padding=(1, 2),
    )

    summary = Table.grid(padding=(0, 2))
    summary.add_column(style="bold")
    summary.add_column()
    summary.add_row("Active Mode:", f"[bold bright_green]{mode['emoji']} {mode['name']}[/bold bright_green]")
    summary.add_row("Pictures:", mode["camera_label"])
    summary.add_row("Buckets:", mode["parts_label"])
    summary.add_row("Sound:", "🔔 ON" if cfg.sound_enabled else "🔇 OFF")
    summary.add_row(
        "Angles:",
        f"🧊 Cube {cfg.cube_angle}°  |  ♻️ Home {cfg.recycle_angle}°  |  "
        f"⚽ Sphere {cfg.sphere_angle}°  |  🔺 Pyramid {cfg.pyramid_angle}°",
    )
    summary.add_row(
        "Timing:",
        f"Belt {cfg.travel_time}s  |  Hold {cfg.bucket_hold_time}s  |  {cfg.pictures_per_shape} photos/shape",
    )

    status_panel = Panel(summary, title="📋 Current Setup", border_style="green", box=box.ROUNDED)

    menu_table = Table(box=box.ROUNDED, border_style="yellow", expand=True, show_header=False)
    menu_table.add_column("Key", style="bold bright_yellow", width=6, justify="center")
    menu_table.add_column("Action", style="bold")
    menu_table.add_column("Description", style="dim")

    menu_table.add_row("S", "▶️  Start Sorting Machine!", "Open the live dashboard and start sorting")
    menu_table.add_row("1-4", "🎮 Quick-Switch Mode", "1=Practice  2=Test Buckets  3=Test Camera  4=Full Machine")
    menu_table.add_row("C", "⚙️  Change Settings", "Edit modes, bucket angles, timing, sound & Detective clues")
    menu_table.add_row("T", "🧪 Test Pi Parts", "Test the Raspberry Pi servo, sensor, and camera one at a time")
    menu_table.add_row("Q", "🚪 Quit", "Turn off the app")

    console.print(banner)
    console.print(status_panel)
    console.print(menu_table)


def run_tui(cfg: MachineSettings, auto_start: bool = False):
    """Entry point for the Terminal UI."""
    console = Console()

    if auto_start:
        run_live_dashboard(console, cfg)

    while True:
        _render_main_menu(console, cfg)
        try:
            choice = Prompt.ask(
                "\nChoose an option ([bold yellow]S[/bold yellow]=Start, "
                "[bold yellow]1-4[/bold yellow]=Mode, [bold yellow]C[/bold yellow]=Settings, "
                "[bold yellow]T[/bold yellow]=Test Parts, [bold yellow]Q[/bold yellow]=Quit)",
                default="s",
            ).strip().lower()
        except (EOFError, KeyboardInterrupt):
            console.print("\n👋 Bye! See you at the next sorting test!")
            break

        if choice in ("s", "start", ""):
            run_live_dashboard(console, cfg)
        elif choice in ("1", "2", "3", "4"):
            cfg.set_mode(int(choice))
            save_settings(cfg)
            picked = cfg.mode_info
            console.print(f"[bold green]✅ Mode set to {picked['emoji']} {picked['name']}![/bold green]")
            time.sleep(0.5)
        elif choice in ("m", "mode"):
            show_mode_picker(console, cfg)
        elif choice in ("c", "settings"):
            show_settings_menu(console, cfg)
        elif choice in ("t", "test"):
            console.clear()
            pi_parts_test.main()
            try:
                Prompt.ask("\nPress Enter to return to the Main Menu", default="")
            except (EOFError, KeyboardInterrupt):
                pass
        elif choice in ("q", "quit", "exit"):
            console.print("\n👋 Bye! Happy sorting!")
            break

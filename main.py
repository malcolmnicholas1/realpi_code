# 👑 main.py: The Boss of Our Sorting Machine!
#
# Destination Imagination Sorting Machine
# Made by: our team's Raspberry Pi Coder 🧑‍💻
#
# The Boss tells every other file when to do its job:
#   🔦 Sensor → 📸 Camera → 🕵️ Detective → 🗳️ Voter → 🦷 Buckets
#
# 🎮 Our 4 Kid-Friendly Modes:
#   Mode 1 (Full Practice)    : 🖼️ Test Photos   + 💡 Pretend Light & Beep
#   Mode 2 (Test the Buckets) : 🖼️ Test Photos   + 🍓 Real Servo & Sensor
#   Mode 3 (Test the Camera)  : 📸 Real Pi Camera + 💡 Pretend Light & Beep
#   Mode 4 (Full Machine)     : 📸 Real Pi Camera + 🍓 Real Servo & Sensor
#
# Lines that start with # are "comments." They are notes for people,
# and the computer skips them.

# ----- 🧰 Bring in our helpers -----
import argparse
import sys
import time  # Python's built-in stopwatch, so we can wait

from motors_and_sensors import (
    get_signal_for_bucket,
    move_buckets,
    real_move_buckets,
    real_wait_for_shape,
    ring_beep,
    start_real_parts,
    stop_real_parts,
    wait_for_shape,
)
from camera import (
    pick_pretend_shape,
    start_real_camera,
    stop_real_camera,
    take_pictures,
    take_real_pictures,
)
from shape_detector import detect_shape  # 🕵️
from voter import count_votes            # 🗳️
from settings import load_settings       # ⚙️

# ----- 🎮 Default Switches (when no settings.json is saved yet) -----
# Change these in the Terminal UI Settings menu (saved to settings.json),
# or pass --mode / --laptop / --pi on the command line!
USE_REAL_CAMERA = True   # True = 📸 Real Pi Camera,  False = 🖼️ Test Photos
USE_REAL_PARTS = True    # True = 🍓 Real Servo/Sensor, False = 💡 Pretend Light & Beep

# ----- 🦷 Default Bucket Slider Angles (in degrees) -----
# 0 = the middle. Minus numbers slide the buckets LEFT. Plus numbers slide them RIGHT.
# The Recycle bucket is in the middle, and it's where the buckets wait (home).
RECYCLE_ANGLE = 0

BUCKET_ANGLES = {
    "cube": -45,
    "sphere": 45,
    "pyramid": 90,
}

# ----- ⏱️ Default Timing (in seconds) -----
# How long a shape takes to ride from the camera to the end of the belt and drop.
TRAVEL_TIME = 2

# How long the buckets wait after the shape drops, before sliding back home to Recycle.
BUCKET_HOLD_TIME = 1


# ----- 🔤 Grammar Helper -----
# Says "1 cube" for one, but "2 cubes" (with an s) for more than one.
# Zero gets an s too: "0 cubes".
def how_many(number, word):
    if number == 1:
        return f"{number} {word}"
    return f"{number} {word}s"


def sleep_interruptible(seconds, stop_event=None):
    """Sleep for `seconds`, waking up early if stop_event is set."""
    if seconds <= 0:
        return True
    if stop_event is None:
        time.sleep(seconds)
        return True
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if stop_event.is_set():
            return False
        remaining = deadline - time.monotonic()
        time.sleep(min(0.05, remaining))
    return not stop_event.is_set()


def setup_hardware(cfg, on_event=None):
    """Wake up ONLY the real Raspberry Pi parts needed for the active mode."""
    def emit(stage, message, data=None):
        if on_event is not None:
            on_event(stage, message, data or {})

    silent = on_event is not None
    try:
        if cfg.use_real_parts:
            emit("starting", "🔌 Waking up the real sensor and servo...")
            start_real_parts(silent=silent)
            real_move_buckets(
                cfg.recycle_angle,
                "Recycle",
                home_angle=cfg.recycle_angle,
                silent=silent,
            )
            emit(
                "home",
                f"🏠 Buckets ready at home ({cfg.recycle_angle}° Recycle).",
                {"angle": cfg.recycle_angle, "bucket": "Recycle"},
            )
        else:
            emit(
                "home",
                f"💡 Pretend Light & Beep ready! Home is {cfg.recycle_angle}° (Recycle).",
                {"angle": cfg.recycle_angle, "bucket": "Recycle"},
            )

        if cfg.use_real_camera:
            emit("starting", "📸 Waking up the real Pi Camera...")
            start_real_camera(silent=silent)
            emit("starting", "📸 Real Pi Camera is ready!")
    except Exception:
        # If one part started and another failed, safely clean up everything!
        teardown_hardware(cfg)
        raise


def teardown_hardware(cfg):
    """Safely turn off any real Raspberry Pi parts that were started."""
    if cfg.use_real_parts:
        try:
            real_move_buckets(
                cfg.recycle_angle,
                "Recycle",
                home_angle=cfg.recycle_angle,
                silent=True,
            )
        except Exception:
            pass
        stop_real_parts()
    if cfg.use_real_camera:
        stop_real_camera()


def run_one_cycle(cfg, sorted_count, on_event=None, stop_event=None, trigger_time=None):
    """Run one complete sort cycle (Camera → Detective → Voter → Buckets → Home).

    Calls on_event(stage, message, data) at every step so the Terminal UI
    (or plain-text runner) can show live progress!
    If `trigger_time` is provided (from time.monotonic() when the beam broke),
    belt travel waiting subtracts the time already spent photographing,
    detecting, and moving the servo so total drop timing matches travel_time.
    """
    cycle_start = time.monotonic() if trigger_time is None else trigger_time

    def emit(stage, message, data=None):
        if on_event is not None:
            on_event(stage, message, data or {})

    # 📸 Step 2: Take pictures (Real Pi Camera OR Test Photos)
    emit("camera", f"📸 Taking {cfg.pictures_per_shape} pictures...")
    if cfg.use_real_camera:
        pictures = take_real_pictures(count=cfg.pictures_per_shape)
        photo_names = [f"camera_frame_{i + 1}" for i in range(len(pictures))]
        emit(
            "camera",
            f"📸 Snapped {len(pictures)} real pictures with the Pi Camera!",
            {"photo_names": photo_names, "count": len(pictures)},
        )
    else:
        pretend_shape = pick_pretend_shape()
        pictures, photo_names = take_pictures(pretend_shape, count=cfg.pictures_per_shape)
        emit(
            "camera",
            f"🖼️ Loaded {len(pictures)} test photos: {', '.join(photo_names)}",
            {"photo_names": photo_names, "count": len(pictures), "pretend_shape": pretend_shape},
        )

    if stop_event is not None and stop_event.is_set():
        return None

    # 🕵️ Step 3: The Detective looks at each picture
    emit("detective", "🕵️ Detective is checking each picture...")
    votes = []
    detector_opts = cfg.detector_options
    for picture in pictures:
        votes.append(detect_shape(picture, options=detector_opts))
    emit(
        "detective",
        f"🕵️ Detective votes: {', '.join(votes)}",
        {"votes": list(votes)},
    )

    if stop_event is not None and stop_event.is_set():
        return None

    # 🗳️ Step 4: The Voter picks the winner
    shape = count_votes(votes)
    emit(
        "voter",
        f"🗳️ The winner is: {shape}!",
        {"votes": list(votes), "winner": shape},
    )

    # 🦷 Step 5: Slide the right bucket (OR flash light + play beep in Pretend mode!)
    bucket_angles = cfg.bucket_angles
    is_known_shape = shape in bucket_angles
    target_angle = bucket_angles[shape] if is_known_shape else cfg.recycle_angle
    bucket_label = shape.title() if is_known_shape else "Recycle"
    signal = get_signal_for_bucket(shape if is_known_shape else "recycle")

    if cfg.use_real_parts:
        if is_known_shape:
            emit(
                "buckets",
                f"🦷 Sliding {bucket_label} bucket under the drop ({target_angle}°)...",
                {"bucket": bucket_label, "shape": shape, "angle": target_angle, "signal": signal},
            )
            real_move_buckets(
                target_angle,
                bucket_label,
                home_angle=cfg.recycle_angle,
                silent=(on_event is not None),
            )
        else:
            emit(
                "buckets",
                "♻️ Not sure about this one! Buckets stay home at Recycle.",
                {"bucket": "Recycle", "shape": "recycle", "angle": cfg.recycle_angle, "signal": signal},
            )
    else:
        # 💡 Pretend Buckets: Flash bright colored light + play beep!
        if on_event is not None:
            ring_beep(signal["beeps"], sound_enabled=cfg.sound_enabled)
            emit(
                "buckets",
                f"💡 FLASH! {signal['emoji']} {signal['label']} (pretend {target_angle}°, "
                f"{signal['beeps']} beep{'s' if signal['beeps'] != 1 else ''})",
                {
                    "bucket": bucket_label,
                    "shape": shape if is_known_shape else "recycle",
                    "angle": target_angle,
                    "signal": signal,
                    "flash": True,
                },
            )
        else:
            if is_known_shape:
                move_buckets(target_angle, bucket_label, sound_enabled=cfg.sound_enabled, flash=True)
            else:
                move_buckets(cfg.recycle_angle, "Recycle", sound_enabled=cfg.sound_enabled, flash=True)

    # ⏱️ Step 6: Wait the REMAINING belt travel time for the shape to drop in
    #    (subtracting time already spent taking photos, thinking, and sliding the servo!)
    elapsed = time.monotonic() - cycle_start
    remaining_travel = max(0.0, cfg.travel_time - elapsed)
    emit(
        "dropping",
        f"⏱️ Waiting {remaining_travel:.1f}s remaining (of {cfg.travel_time:.1f}s) for the shape to drop into {bucket_label}...",
        {
            "travel_time": cfg.travel_time,
            "remaining_travel": remaining_travel,
            "bucket": bucket_label,
            "angle": target_angle,
        },
    )
    if not sleep_interruptible(remaining_travel, stop_event):
        return None

    # 🏠 Step 7: Slide back home to Recycle, and add it to the scoreboard
    if is_known_shape:
        if not sleep_interruptible(cfg.bucket_hold_time, stop_event):
            return None
        if cfg.use_real_parts:
            real_move_buckets(
                cfg.recycle_angle,
                "Recycle",
                home_angle=cfg.recycle_angle,
                silent=(on_event is not None),
            )
        sorted_count[shape] = sorted_count[shape] + 1
    else:
        sorted_count["recycle"] = sorted_count["recycle"] + 1

    emit(
        "home",
        f"🏠 Back at home ({cfg.recycle_angle}° Recycle). Score updated!",
        {
            "angle": cfg.recycle_angle,
            "bucket": "Recycle",
            "sorted_count": dict(sorted_count),
            "winner": shape,
        },
    )
    return shape


# ===================================================================
# 📜 PLAIN-TEXT RUNNER (used with --plain or non-interactive terminals)
# ===================================================================
def run_plain_mode(cfg):
    mode = cfg.mode_info
    print(f"🤖 Sorting machine is ON! ({mode['emoji']} {mode['name']})")
    print(f"   Camera: {mode['camera_label']}  |  Buckets: {mode['parts_label']}")
    if not cfg.use_real_parts:
        print("   Press Enter to trigger a shape, or type 'stop' to turn the machine off.")
    else:
        print("   Press Ctrl+C to turn the machine off.")

    sorted_count = {"cube": 0, "sphere": 0, "pyramid": 0, "recycle": 0}

    def plain_event(stage, message, data):
        print(message)

    try:
        setup_hardware(cfg, on_event=plain_event)

        while True:
            # 🔦 Step 1: Wait for a shape (or "stop" / Ctrl+C)
            if cfg.use_real_parts:
                got_shape = real_wait_for_shape()
            else:
                got_shape = wait_for_shape()

            if not got_shape:
                print("🤖 Sorting machine is OFF. Bye!")
                break

            trigger_time = time.monotonic()
            run_one_cycle(
                cfg,
                sorted_count,
                on_event=plain_event,
                trigger_time=trigger_time,
            )

            # 📊 Show the scoreboard
            print(
                f"📊 So far: {how_many(sorted_count['cube'], 'cube')}, "
                f"{how_many(sorted_count['sphere'], 'sphere')}, "
                f"{how_many(sorted_count['pyramid'], 'pyramid')}, "
                f"{sorted_count['recycle']} recycled"
            )
    except KeyboardInterrupt:
        print("\n🤖 Sorting machine is OFF. Bye!")
    finally:
        teardown_hardware(cfg)


# ===================================================================
# ▶️ COMMAND-LINE ENTRY POINT (realpi-sort / python3 main.py)
# ===================================================================
def build_arg_parser():
    parser = argparse.ArgumentParser(
        prog="realpi-sort",
        description="🤖 Destination Imagination Raspberry Pi Shape-Sorting Machine!",
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--mode",
        choices=["1", "2", "3", "4", "full-practice", "test-buckets", "test-camera", "full-machine"],
        help=(
            "Pick an operating mode: "
            "1/full-practice (Test Photos + Pretend Light & Beep), "
            "2/test-buckets (Test Photos + Real Servo), "
            "3/test-camera (Real Camera + Pretend Light & Beep), "
            "4/full-machine (Real Camera + Real Servo)"
        ),
    )
    mode_group.add_argument(
        "--laptop",
        action="store_true",
        help="Shortcut for Mode 1 (Full Practice: Test Photos + Pretend Light & Beep).",
    )
    mode_group.add_argument(
        "--pi",
        action="store_true",
        help="Shortcut for Mode 4 (Full Machine: Real Pi Camera + Real Servo & Sensor).",
    )
    parser.add_argument(
        "--no-sound",
        action="store_true",
        help="Mute terminal beeps in Pretend Buckets modes.",
    )
    parser.add_argument(
        "--plain",
        action="store_true",
        help="Use simple scrolling text output instead of the Terminal UI.",
    )
    parser.add_argument(
        "--start",
        action="store_true",
        help="Jump straight into the live running dashboard.",
    )
    return parser


def main(argv=None):
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    # Load saved settings (or defaults if settings.json doesn't exist yet)
    cfg = load_settings()

    # Apply any command-line overrides for this run
    if args.laptop:
        cfg.set_mode(1)
    elif args.pi:
        cfg.set_mode(4)
    elif args.mode:
        cfg.set_mode(args.mode)

    if args.no_sound:
        cfg.sound_enabled = False

    # Use plain text if requested or if stdin/stdout isn't an interactive terminal
    interactive = sys.stdin.isatty() and sys.stdout.isatty()
    if args.plain or not interactive:
        run_plain_mode(cfg)
        return

    try:
        from tui import run_tui
    except ImportError:
        print("⚠️ 'rich' is not installed, starting in plain text mode...")
        run_plain_mode(cfg)
        return

    run_tui(cfg, auto_start=args.start)


if __name__ == "__main__":
    main()

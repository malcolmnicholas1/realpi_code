"""Unit tests for main.py, hardware safety, belt timing, and TUI key handling."""

import sys
import threading
import types

import pytest

import camera
import main as boss
import motors_and_sensors
from settings import MachineSettings
import tui


def test_sleep_interruptible_stops_early():
    stop_event = threading.Event()
    stop_event.set()
    assert boss.sleep_interruptible(5.0, stop_event=stop_event) is False


def test_run_one_cycle_subtracts_elapsed_time_from_travel_time(monkeypatch):
    cfg = MachineSettings(
        use_real_camera=False,
        use_real_parts=False,
        sound_enabled=False,
        travel_time=2.0,
        bucket_hold_time=0.5,
        pictures_per_shape=3,
    )

    # Simulate a fake monotonic clock that starts at 100.0
    now = {"t": 100.0}

    def fake_monotonic():
        return now["t"]

    def fake_take_pictures(shape_name, count=None):
        now["t"] += 0.3  # camera took 0.3s
        return ["pic"] * 3, ["cube_big.png"] * 3

    def fake_detect_shape(picture, options=None):
        now["t"] += 0.1  # each detection takes 0.1s (0.3s total)
        return "cube"

    sleeps = []

    def fake_sleep_interruptible(seconds, stop_event=None):
        sleeps.append(seconds)
        now["t"] += seconds
        return True

    monkeypatch.setattr(boss.time, "monotonic", fake_monotonic)
    monkeypatch.setattr(boss, "pick_pretend_shape", lambda: "cube")
    monkeypatch.setattr(boss, "take_pictures", fake_take_pictures)
    monkeypatch.setattr(boss, "detect_shape", fake_detect_shape)
    monkeypatch.setattr(boss, "sleep_interruptible", fake_sleep_interruptible)
    monkeypatch.setattr(boss, "ring_beep", lambda *a, **kw: None)

    sorted_count = {"cube": 0, "sphere": 0, "pyramid": 0, "recycle": 0}
    events = []
    winner = boss.run_one_cycle(
        cfg,
        sorted_count,
        on_event=lambda s, m, d: events.append((s, m, d)),
        trigger_time=100.0,
    )

    assert winner == "cube"
    assert sorted_count["cube"] == 1
    # 0.3s camera + 0.3s detection = 0.6s elapsed, so remaining travel time should be 1.4s (not 2.0s!)
    assert sleeps[0] == pytest.approx(1.4, abs=1e-6)
    assert sleeps[1] == pytest.approx(0.5, abs=1e-6)


def test_run_one_cycle_tie_goes_to_recycle(monkeypatch):
    cfg = MachineSettings(
        use_real_camera=False,
        use_real_parts=False,
        sound_enabled=False,
        travel_time=0.0,
        bucket_hold_time=0.0,
        pictures_per_shape=3,
    )
    guesses = iter(["cube", "sphere", "pyramid"])

    monkeypatch.setattr(boss, "pick_pretend_shape", lambda: "cube")
    monkeypatch.setattr(boss, "take_pictures", lambda shape, count=None: (["p1", "p2", "p3"], ["a", "b", "c"]))
    monkeypatch.setattr(boss, "detect_shape", lambda pic, options=None: next(guesses))
    monkeypatch.setattr(boss, "ring_beep", lambda *a, **kw: None)

    sorted_count = {"cube": 0, "sphere": 0, "pyramid": 0, "recycle": 0}
    winner = boss.run_one_cycle(cfg, sorted_count, on_event=lambda s, m, d: None)

    assert winner == "recycle"
    assert sorted_count["recycle"] == 1
    assert sorted_count["cube"] == 0


def test_setup_hardware_cleans_up_on_partial_failure(monkeypatch):
    cfg = MachineSettings(use_real_camera=True, use_real_parts=True)
    calls = []

    monkeypatch.setattr(boss, "start_real_parts", lambda silent=False: calls.append(("start_parts", silent)))
    monkeypatch.setattr(boss, "real_move_buckets", lambda *a, **kw: calls.append(("move",)))
    monkeypatch.setattr(
        boss,
        "start_real_camera",
        lambda silent=False: (_ for _ in ()).throw(RuntimeError("camera unplugged")),
    )
    monkeypatch.setattr(boss, "teardown_hardware", lambda c: calls.append(("teardown",)))

    with pytest.raises(RuntimeError, match="camera unplugged"):
        boss.setup_hardware(cfg, on_event=lambda s, m, d: None)

    assert ("start_parts", True) in calls
    assert ("teardown",) in calls


def test_start_real_parts_cleans_up_beam_if_servo_fails(monkeypatch):
    closed = []
    button_kwargs = {}

    class FakeButton:
        def __init__(self, pin, **kwargs):
            button_kwargs["pin"] = pin
            button_kwargs.update(kwargs)

        def close(self):
            closed.append("beam")

    def failing_servo(*args, **kwargs):
        raise RuntimeError("servo init failed")

    fake_gpiozero = types.SimpleNamespace(Button=FakeButton, AngularServo=failing_servo)
    monkeypatch.setitem(sys.modules, "gpiozero", fake_gpiozero)
    monkeypatch.setattr(motors_and_sensors, "beam", None)
    monkeypatch.setattr(motors_and_sensors, "servo", None)

    with pytest.raises(RuntimeError, match="servo init failed"):
        motors_and_sensors.start_real_parts(silent=True)

    assert button_kwargs["pin"] == 17
    assert button_kwargs["bounce_time"] == pytest.approx(0.03)
    assert closed == ["beam"]
    assert motors_and_sensors.beam is None
    assert motors_and_sensors.servo is None


def test_hardware_functions_guard_against_uninitialized_state(monkeypatch):
    monkeypatch.setattr(motors_and_sensors, "beam", None)
    monkeypatch.setattr(motors_and_sensors, "servo", None)
    monkeypatch.setattr(camera, "real_camera", None)

    with pytest.raises(RuntimeError, match="start_real_parts"):
        motors_and_sensors.real_wait_for_shape()
    with pytest.raises(RuntimeError, match="start_real_parts"):
        motors_and_sensors.real_move_buckets(0, "Recycle")
    with pytest.raises(RuntimeError, match="start_real_camera"):
        camera.take_real_pictures()


def test_take_real_pictures_has_no_trailing_sleep(monkeypatch):
    class FakeCam:
        def capture_array(self):
            return "frame"

    sleeps = []
    monkeypatch.setattr(camera, "real_camera", FakeCam())
    monkeypatch.setattr(camera.time, "sleep", lambda s: sleeps.append(s))

    pics = camera.take_real_pictures(count=3)
    assert len(pics) == 3
    assert len(sleeps) == 2


def test_tui_read_single_key_ignores_arrow_escape_sequence(monkeypatch):
    # Simulate pressing Up Arrow: bytes b"\x1b", b"[", b"A"
    stream = iter([b"\x1b", b"[", b"A"])

    class FakeStdin:
        def isatty(self):
            return True

        def fileno(self):
            return 0

    select_results = iter([([0], [], []), ([0], [], []), ([0], [], []), ([], [], [])])

    monkeypatch.setattr(tui, "HAS_TERMIOS", True)
    monkeypatch.setattr(tui.sys, "stdin", FakeStdin())
    monkeypatch.setattr(tui.select, "select", lambda *a, **kw: next(select_results))
    monkeypatch.setattr(tui.os, "read", lambda fd, n: next(stream))

    assert tui._read_single_key(timeout=0.01) is None


def test_tui_read_single_key_accepts_standalone_escape(monkeypatch):
    class FakeStdin:
        def isatty(self):
            return True

        def fileno(self):
            return 0

    select_results = iter([([0], [], []), ([], [], [])])

    monkeypatch.setattr(tui, "HAS_TERMIOS", True)
    monkeypatch.setattr(tui.sys, "stdin", FakeStdin())
    monkeypatch.setattr(tui.select, "select", lambda *a, **kw: next(select_results))
    monkeypatch.setattr(tui.os, "read", lambda fd, n: b"\x1b")

    assert tui._read_single_key(timeout=0.01) == "\x1b"

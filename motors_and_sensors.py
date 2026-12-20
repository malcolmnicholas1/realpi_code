# ⚙️ motors_and_sensors.py: The Hands & Ears of Our Sorting Machine!
#
# 👂 The Ears: listen to the break-beam sensor ("A shape is coming!")
# ✋ The Hands: turn the servo, which spins the pinion gear and slides
#    the buckets on the rack, so the right bucket is under the falling shape
#
# This file has TWO kinds of parts:
#   💡 PRETEND parts (Light & Beep): flashes a bright color light + plays a beep!
#   🍓 REAL parts (Raspberry Pi): talks to the real break-beam sensor & servo!
# Our 4 Modes pick whether to use Pretend parts or Real parts.

import sys
import time  # Python's built-in stopwatch, so we can wait


# ----- 💡 Pretend Light & Beep Signals (for Pretend Buckets modes) -----
# Each bucket gets its own bright color light and beep pattern so you can
# tell right away which bucket won—even without a servo hooked up!
SHAPE_SIGNALS = {
    "cube": {
        "emoji": "🧊",
        "label": "CUBE BUCKET",
        "color": "cyan",
        "ansi": "\033[1;46;30m",
        "beeps": 1,
    },
    "sphere": {
        "emoji": "⚽",
        "label": "SPHERE BUCKET",
        "color": "green",
        "ansi": "\033[1;42;30m",
        "beeps": 2,
    },
    "pyramid": {
        "emoji": "🔺",
        "label": "PYRAMID BUCKET",
        "color": "yellow",
        "ansi": "\033[1;43;30m",
        "beeps": 3,
    },
    "recycle": {
        "emoji": "♻️",
        "label": "RECYCLE BUCKET",
        "color": "magenta",
        "ansi": "\033[1;45;37m",
        "beeps": 1,
    },
}


def get_signal_for_bucket(bucket_name):
    """Look up the color light and beep count for a bucket name."""
    key = (bucket_name or "recycle").strip().lower()
    return SHAPE_SIGNALS.get(key, SHAPE_SIGNALS["recycle"])


def ring_beep(times=1, sound_enabled=True):
    """Play a gentle terminal beep (if sound is turned on)."""
    if not sound_enabled:
        return
    for index in range(max(1, int(times))):
        sys.stdout.write("\a")
        sys.stdout.flush()
        if index + 1 < times:
            time.sleep(0.12)


# ----- 🔦 The Pretend Sensor -----
# On the real machine, a shape breaks the light beam.
# With Pretend Parts, YOU are the sensor: press Enter when a shape is coming!
# Type "stop" instead to turn the machine off.
# It gives back True if a shape is coming, or False if you typed "stop".
def wait_for_shape():
    # 🛟 "try" means: try this, and if something goes wrong, don't crash!
    # If there are no more answers to read (like pressing Ctrl-D),
    # Python gives us an EOFError ("End Of File"). We treat that like "stop".
    try:
        answer = input("\n🔦 Press Enter when a shape is coming (or type stop)... ")
    except (EOFError, KeyboardInterrupt):
        print()  # start a fresh line so the goodbye message looks neat
        return False

    if answer.strip().lower() == "stop":
        return False
    print("🔦 A shape is coming!")
    return True


# ----- 🦷 The Pretend Bucket Slider (Light & Beep Simulator!) -----
# On the real machine, this turns the servo to slide the buckets on the rack.
# With Pretend Parts, it flashes a bright colored light banner and plays a beep!
def move_buckets(angle, bucket_name, sound_enabled=True, flash=True):
    if angle < 0:
        direction = "LEFT"
    elif angle > 0:
        direction = "RIGHT"
    else:
        direction = "to the MIDDLE"

    signal = get_signal_for_bucket(bucket_name)
    if flash and bucket_name.strip().lower() != "recycle":
        reset = "\033[0m"
        ring_beep(signal["beeps"], sound_enabled=sound_enabled)
        print(
            f"{signal['ansi']} 💡 FLASH! {signal['emoji']} {signal['label']} "
            f"(pretend servo {angle}°, {signal['beeps']} beep{'s' if signal['beeps'] != 1 else ''}) 💡 {reset}"
        )
    else:
        print(f"🦷 Pretend buckets slide {direction} so the {bucket_name} bucket is under the drop! (servo {angle}°)")


# ===================================================================
# 🍓 THE REAL PARTS (Raspberry Pi only!)
# ===================================================================
# These only work on the Raspberry Pi, with the parts wired up.
# A laptop never runs this part, so it doesn't need the Pi's tools.
#
# 🔌 Wiring:
#    Break-beam sensor signal ➡️ GPIO 17 (Physical Pin 11)
#    Servo signal             ➡️ GPIO 18 (Physical Pin 12)
#    ⚠️ Always unplug the Pi before you plug in or move wires!

# These start out empty. start_real_parts() fills them in.
beam = None    # 🔦 the break-beam sensor
servo = None   # 🦷 the servo that turns the pinion gear


# ----- 🔌 Wake Up the Real Parts -----
# The Boss calls this ONE time, when the machine turns on in a Real Parts mode.
def start_real_parts(silent=False):
    global beam, servo   # "global" means: fill in the empty ones up above

    if beam is not None and servo is not None:
        return

    # gpiozero is the Pi's tool for talking to sensors and motors.
    # We bring it in HERE (not at the top) so a laptop never needs it.
    from gpiozero import Button, AngularServo

    try:
        # 🔦 The break-beam sensor works like a button:
        #    beam blocked by a shape = "pressed", beam clear = "released".
        #    bounce_time ignores tiny electrical flickers at the edge of a shape!
        beam = Button(17, pull_up=True, bounce_time=0.03)

        # 🦷 The servo can turn from -90° (all the way LEFT) to 90° (all the way RIGHT).
        #    The pulse widths are the "secret code" our servo understands.
        #    (These numbers work for SG90 and MG90S servos.)
        servo = AngularServo(
            18,
            min_angle=-90,
            max_angle=90,
            min_pulse_width=0.0005,
            max_pulse_width=0.0025,
        )
    except Exception:
        # Clean up any pin that already opened so we don't leak GPIO resources
        stop_real_parts()
        raise

    if not silent:
        print("🔌 Real sensor and servo are ready!")


# ----- 😴 Turn Off the Real Parts Safely -----
# Called when the machine stops so the servo rests and GPIO pins are freed.
def stop_real_parts():
    global beam, servo
    if servo is not None:
        try:
            servo.detach()
        except Exception:
            pass
        try:
            servo.close()
        except Exception:
            pass
        servo = None

    if beam is not None:
        try:
            beam.close()
        except Exception:
            pass
        beam = None


# ----- 🔦 The Real Sensor -----
# Waits until a shape breaks the light beam (or until stopped / manual trigger).
# Press Ctrl+C (or Q in the TUI) to turn the machine off.
# Returns True if a shape is coming, or False if we should stop.
def real_wait_for_shape(stop_event=None, manual_trigger=None, silent=False):
    if beam is None:
        raise RuntimeError(
            "Real break-beam sensor is not started yet! Call start_real_parts() first."
        )
    if not silent:
        print("\n🔦 Waiting for a shape to break the beam... (press Ctrl+C to stop)")

    # If the TUI passed a stop_event, poll gently so pressing Q stops right away!
    if stop_event is not None or manual_trigger is not None:
        try:
            # 1️⃣ First wait until the previous shape clears the beam
            while beam.is_pressed:
                if stop_event is not None and stop_event.is_set():
                    return False
                if manual_trigger is not None and manual_trigger.is_set():
                    manual_trigger.clear()
                    return True
                time.sleep(0.05)

            # 2️⃣ Then wait for a new shape to break the beam (or manual trigger)
            while not beam.is_pressed:
                if stop_event is not None and stop_event.is_set():
                    return False
                if manual_trigger is not None and manual_trigger.is_set():
                    manual_trigger.clear()
                    return True
                time.sleep(0.05)
        except KeyboardInterrupt:
            return False
        if not silent:
            print("🔦 A shape broke the beam!")
        return True

    # Simple blocking mode when running without the TUI
    try:
        beam.wait_for_release()   # 1️⃣ First make sure the LAST shape is gone
        beam.wait_for_press()     # 2️⃣ Then wait for a NEW shape to block the beam
    except KeyboardInterrupt:     # 🛑 Someone pressed Ctrl+C
        return False
    if not silent:
        print("🔦 A shape broke the beam!")
    return True


# ----- 🦷 The Real Bucket Slider -----
# Turns the servo to an angle, which slides the buckets on the rack.
def real_move_buckets(angle, bucket_name, home_angle=0, silent=False):
    if servo is None:
        raise RuntimeError(
            "Real servo is not started yet! Call start_real_parts() first."
        )
    if not silent:
        print(f"🦷 The servo slides the {bucket_name} bucket under the drop! (servo {angle}°)")
    servo.angle = angle
    time.sleep(0.5)   # give the servo half a second to get there

    # 🤫 Shhh! At home (Recycle), we let the servo rest.
    #    This stops the little shaky "jitter" servos sometimes do while waiting.
    #    It wakes up again the next time we give it an angle.
    if angle == home_angle:
        servo.detach()

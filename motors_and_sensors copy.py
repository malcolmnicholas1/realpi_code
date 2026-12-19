# ⚙️ motors_and_sensors.py: The Hands & Ears of Our Sorting Machine!
#
# 👂 The Ears: listen to the break-beam sensor ("A shape is coming!")
# ✋ The Hands: turn the servo, which spins the pinion gear and slides
#    the buckets on the rack, so the right bucket is under the falling shape
#
# This file has TWO kinds of parts:
#   💻 PRETEND parts for Laptop Mode (at the top)
#   🍓 REAL parts for the Raspberry Pi (at the bottom, added Dec 13 for Session 8)
# The LAPTOP_MODE switch in main.py picks which ones to use.

import time  # Python's built-in stopwatch, so we can wait


# ----- 🔦 The Pretend Sensor -----
# On the real machine, a shape breaks the light beam.
# On the laptop, YOU are the sensor: press Enter when a shape is coming!
# Type "stop" instead to turn the machine off.
# It gives back True if a shape is coming, or False if you typed "stop".
def wait_for_shape():
    # 🛟 "try" means: try this, and if something goes wrong, don't crash!
    # If there are no more answers to read (like pressing Ctrl-D),
    # Python gives us an EOFError ("End Of File"). We treat that like "stop".
    try:
        answer = input("\n🔦 Press Enter when a shape is coming (or type stop)... ")
    except EOFError:
        print()  # start a fresh line so the goodbye message looks neat
        return False

    if answer.strip().lower() == "stop":
        return False
    print("🔦 A shape is coming!")
    return True


# ----- 🦷 The Pretend Bucket Slider (Rack and Pinion) -----
# A rack is a straight bar with teeth. A pinion is a round gear with teeth.
# When the servo turns the pinion gear, it pushes the rack sideways,
# and the buckets ride along on top of the rack!
#
# On the real machine, this turns the servo to an angle.
# On the laptop, it prints a message so we can see what the buckets WOULD do.
def move_buckets(angle, bucket_name):
    if angle < 0:
        direction = "LEFT"
    elif angle > 0:
        direction = "RIGHT"
    else:
        direction = "to the MIDDLE"

    print(f"🦷 Buckets slide {direction} so the {bucket_name} bucket is under the drop! (servo {angle}°)")


# ===================================================================
# 🍓 THE REAL PARTS (Raspberry Pi only!)
# ===================================================================
# 🆕 Session 8: These only work on the Raspberry Pi, with the parts wired up.
# The laptop never runs this part, so it doesn't need the Pi's tools.
#
# 🔌 Wiring (from our pin table in ARCHITECTURE.md):
#    Break-beam sensor signal ➡️ GPIO 17 (Physical Pin 11)
#    Servo signal             ➡️ GPIO 18 (Physical Pin 12)
#    ⚠️ Always unplug the Pi before you plug in or move wires!

# These start out empty. start_real_parts() fills them in.
beam = None    # 🔦 the break-beam sensor
servo = None   # 🦷 the servo that turns the pinion gear


# ----- 🔌 Wake Up the Real Parts -----
# The Boss calls this ONE time, when the machine turns on.
def start_real_parts():
    global beam, servo   # "global" means: fill in the empty ones up above

    # gpiozero is the Pi's tool for talking to sensors and motors.
    # We bring it in HERE (not at the top) so the laptop never needs it.
    from gpiozero import Button, AngularServo

    # 🔦 The break-beam sensor works like a button:
    #    beam blocked by a shape = "pressed", beam clear = "released".
    beam = Button(17, pull_up=True)

    # 🦷 The servo can turn from -90° (all the way LEFT) to 90° (all the way RIGHT).
    #    The pulse widths are the "secret code" our servo understands.
    #    (These numbers work for SG90 and MG90S servos.)
    servo = AngularServo(18, min_angle=-90, max_angle=90,
                         min_pulse_width=0.0005, max_pulse_width=0.0025)
    print("🔌 Real sensor and servo are ready!")


# ----- 🔦 The Real Sensor -----
# Waits until a shape breaks the light beam.
# Press Ctrl+C to turn the machine off.
# It gives back True if a shape is coming, or False if you pressed Ctrl+C.
def real_wait_for_shape():
    print("\n🔦 Waiting for a shape to break the beam... (press Ctrl+C to stop)")
    try:
        beam.wait_for_release()   # 1️⃣ First make sure the LAST shape is gone
        beam.wait_for_press()     # 2️⃣ Then wait for a NEW shape to block the beam
    except KeyboardInterrupt:     # 🛑 Someone pressed Ctrl+C
        return False
    print("🔦 A shape broke the beam!")
    return True


# ----- 🦷 The Real Bucket Slider -----
# Turns the servo to an angle, which slides the buckets on the rack.
def real_move_buckets(angle, bucket_name):
    print(f"🦷 The servo slides the {bucket_name} bucket under the drop! (servo {angle}°)")
    servo.angle = angle
    time.sleep(0.5)   # give the servo half a second to get there

    # 🤫 Shhh! At home (0°, Recycle), we let the servo rest.
    #    This stops the little shaky "jitter" servos sometimes do while waiting.
    #    It wakes up again the next time we give it an angle.
    if angle == 0:
        servo.detach()

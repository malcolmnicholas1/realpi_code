# 👑 main.py: The Boss of Our Sorting Machine!
#
# Destination Imagination Sorting Machine
# Made by: our team's Raspberry Pi Coder 🧑‍💻
#
# The Boss tells every other file when to do its job:
#   🔦 Sensor → 📸 Camera → 🕵️ Detective → 🗳️ Voter → 🦷 Buckets
#
# Lines that start with # are "comments." They are notes for people,
# and the computer skips them.

# ----- 🧰 Bring in our helpers -----
import time  # Python's built-in stopwatch, so we can wait
from motors_and_sensors import wait_for_shape, move_buckets   # 🔦 + 🦷 (pretend)
from motors_and_sensors import start_real_parts, real_wait_for_shape, real_move_buckets  # 🍓 (real)
from camera import pick_pretend_shape, take_pictures        # 📸 (pretend)
from camera import start_real_camera, take_real_pictures    # 📸 (real)
from shape_detector import detect_shape                     # 🕵️
from voter import count_votes                               # 🗳️

# ----- 💻 The Laptop Mode Switch -----
# True  = testing on the laptop with PRETEND parts (no Pi needed!)
# False = running on the REAL Raspberry Pi with real parts
LAPTOP_MODE = False

# ----- 🦷 Bucket Slider Angles (in degrees) -----
# 🆕 Nov 30 meeting: No more gate! The servo turns a pinion gear that slides
# the buckets on a rack, so the right bucket ends up under the falling shape.
#
# 0 = the middle. Minus numbers slide the buckets LEFT. Plus numbers slide them RIGHT.
# The Recycle bucket is in the middle, and it's where the buckets wait (home).
RECYCLE_ANGLE = 0

# Practice angles for now! Change them once the Collector Builder
# builds the rack and buckets.
BUCKET_ANGLES = {
    "cube": -45,
    "sphere": 45,
    "pyramid": 90,
}

# ----- ⏱️ Timing (in seconds) -----
# How long a shape takes to ride from the camera to the end of the belt and drop.
# This is our GUESS. We'll measure the real time once the belt is built!
TRAVEL_TIME = 2

# How long the buckets wait after the shape drops, before sliding back home to Recycle.
BUCKET_HOLD_TIME = 1


# ----- 🔤 Grammar Helper -----
# Says "1 cube" for one, but "2 cubes" (with an s) for more than one.
# Zero gets an s too: "0 cubes".
def how_many(number, word):
    if number == 1:
        return f"{number} {word}"
    else:
        return f"{number} {word}s"


# ===================================================================
# ▶️ THE MACHINE STARTS HERE!
# ===================================================================
# 🆕 Session 6: The whole team works together!
#   🔦 Sensor → 📸 Camera → 🕵️ Detective → 🗳️ Voter → 🦷 Buckets

# 🆕 Session 8: The switch picks PRETEND parts or REAL parts!
if LAPTOP_MODE:
    print("🤖 Sorting machine is ON! (💻 Laptop Mode, with pretend parts)")
    print("Type 'stop' to turn the machine off.")
else:
    print("🤖 Sorting machine is ON! (🍓 Pi Mode, with REAL parts!)")
    start_real_parts()    # 🔌 wake up the sensor and servo
    start_real_camera()   # 📸 wake up the Pi Camera
    # 🔄 Swap in the real helpers! From now on, when the Boss says
    #    wait_for_shape or move_buckets, it uses the REAL ones.
    wait_for_shape = real_wait_for_shape
    move_buckets = real_move_buckets

move_buckets(RECYCLE_ANGLE, "Recycle")  # start at home

# 📊 Scoreboard: how many shapes went to each bucket
sorted_count = {"cube": 0, "sphere": 0, "pyramid": 0, "recycle": 0}

while True:
    # 🔦 Step 1: Wait for a shape (or "stop")
    if not wait_for_shape():
        print("🤖 Sorting machine is OFF. Bye!")
        break

    # 📸 Step 2: Take 3 pictures
    if LAPTOP_MODE:
        # 💻 Pick a pretend shape and open its practice photos
        pretend_shape = pick_pretend_shape()
        pictures, photo_names = take_pictures(pretend_shape)
        print(f"📸 Took {len(pictures)} pictures: {', '.join(photo_names)}")
    else:
        # 🍓 Snap 3 real pictures with the Pi Camera
        pictures = take_real_pictures()
        print(f"📸 Took {len(pictures)} pictures with the Pi Camera.")

    # 🕵️ Step 3: The Detective looks at each picture
    votes = []
    for picture in pictures:
        votes.append(detect_shape(picture))
    print(f"🕵️ Votes: {', '.join(votes)}")

    # 🗳️ Step 4: The Voter picks the winner
    shape = count_votes(votes)
    print(f"🗳️ The winner is: {shape}!")

    # 🦷 Step 5: Slide the right bucket under the drop RIGHT AWAY,
    #    while the shape is still riding the belt. (Sliding takes a moment!)
    if shape in BUCKET_ANGLES:
        move_buckets(BUCKET_ANGLES[shape], shape.title())
    else:
        # "nothing", "unknown", or a tie ➡️ another try!
        print("♻️ Not sure about this one! The buckets stay home, so it drops into the Recycle bucket.")

    # ⏱️ Step 6: Wait for the shape to reach the end of the belt and drop in
    print(f"⏱️ Waiting {TRAVEL_TIME} seconds for the shape to drop into its bucket...")
    time.sleep(TRAVEL_TIME)

    # 🏠 Step 7: Slide back home to Recycle, and add it to the scoreboard
    if shape in BUCKET_ANGLES:
        time.sleep(BUCKET_HOLD_TIME)
        move_buckets(RECYCLE_ANGLE, "Recycle")  # back home
        sorted_count[shape] = sorted_count[shape] + 1
    else:
        sorted_count["recycle"] = sorted_count["recycle"] + 1

    # 📊 Show the scoreboard
    #    (how_many adds the "s" only when it's needed!)
    print(f"📊 So far: {how_many(sorted_count['cube'], 'cube')}, "
          f"{how_many(sorted_count['sphere'], 'sphere')}, "
          f"{how_many(sorted_count['pyramid'], 'pyramid')}, "
          f"{sorted_count['recycle']} recycled")

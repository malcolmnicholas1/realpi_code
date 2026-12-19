# 🧪 pi_parts_test.py: Test Each Real Part, One at a Time!
#
# 🆕 Session 8. Run this ON THE RASPBERRY PI, not on the laptop.
#
# Before the whole machine runs, we check each part by itself:
#   1. 🦷 Servo   (Part 8C + 8F): Type an angle and watch the buckets slide!
#   2. 🔦 Sensor  (Part 8D): Does it notice a hand in the beam?
#   3. 📸 Camera  (Part 8E): Does it take a photo? What does the Detective say?
#
# How to run it on the Pi:   python3 pi_parts_test.py

import os
import time
import cv2   # OpenCV: our picture tool

import motors_and_sensors   # 🔦 + 🦷 the real sensor and servo live in here
import camera               # 📸 the real Pi Camera lives in here
from shape_detector import detect_shape        # 🕵️


# ----- 🦷 Test 1: The Servo -----
# Type any angle and watch the buckets slide there.
# 🎯 Part 8F: Use this with the Collector Builder to find the angle that puts
#    each bucket right under the drop. Then write those angles in BUCKET_ANGLES
#    in main.py!
def test_servo():
    print("\n🦷 Servo test! First, the buckets go home to Recycle (0°).")
    motors_and_sensors.start_real_parts()
    motors_and_sensors.real_move_buckets(0, "Recycle")

    while True:
        answer = input("\nType an angle from -90 to 90 (or just press Enter to stop): ").strip()
        if answer == "":
            break
        try:
            angle = int(answer)          # turn the typed words into a number
        except ValueError:
            print("🤷 That's not a number. Try something like 45 or -45.")
            continue
        if angle < -90 or angle > 90:
            print("⚠️ The servo can only go from -90 to 90.")
            continue
        motors_and_sensors.real_move_buckets(angle, f"{angle}°")

    motors_and_sensors.real_move_buckets(0, "Recycle")   # back home
    print("✅ Servo test done! Write down the angle for each bucket.")


# ----- 🔦 Test 2: The Sensor -----
def test_sensor():
    print("\n🔦 Sensor test! Wave your hand through the beam 3 times.")
    motors_and_sensors.start_real_parts()
    for wave in range(3):
        if not motors_and_sensors.real_wait_for_shape():
            break   # someone pressed Ctrl+C
        print(f"👋 Wave {wave + 1} of 3: I saw it!")
    print("✅ Sensor test done!")
    print("🤔 Did it say \"I saw it\" with NOTHING in the beam? Then the sensor")
    print("   might be wired backwards. Ask the coach for help!")


# ----- 📸 Test 3: The Camera -----
# Takes 3 photos, saves them in a real_photos/ folder, and asks the Detective
# what it sees. Put a shape in front of the dark cardboard wall first!
def test_camera():
    print("\n📸 Camera test! Put a shape in front of the camera.")
    camera.start_real_camera()
    input("Press Enter when the shape is ready... ")

    os.makedirs("real_photos", exist_ok=True)
    pictures = camera.take_real_pictures()
    for number, picture in enumerate(pictures, start=1):
        file_name = f"real_photos/photo_{time.strftime('%H%M%S')}_{number}.png"
        cv2.imwrite(file_name, picture)
        print(f"💾 Saved {file_name}  🕵️ Detective says: {detect_shape(picture)}")
    print("✅ Camera test done! Copy the real_photos folder to the laptop to look at them.")


# ----- 📋 The Menu -----
print("🧪 Which part do you want to test?")
print("   1 = 🦷 Servo     2 = 🔦 Sensor     3 = 📸 Camera")
choice = input("Type 1, 2, or 3: ").strip()

if choice == "1":
    test_servo()
elif choice == "2":
    test_sensor()
elif choice == "3":
    test_camera()
else:
    print("🤷 Hmm, I only know 1, 2, or 3. Run me again!")

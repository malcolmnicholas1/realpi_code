# 🧪 pi_parts_test.py: Test Each Real Part, One at a Time!
#
# Run this ON THE RASPBERRY PI, not on the laptop.
#
# Before the whole machine runs, we check each part by itself:
#   1. 🦷 Servo   (Part 8C + 8F): Type an angle and watch the buckets slide!
#   2. 🔦 Sensor  (Part 8D): Does it notice a hand in the beam?
#   3. 📸 Camera  (Part 8E): Does it take a photo? What does the Detective say?
#
# How to run it on the Pi:
#   realpi-test       (or: python3 pi_parts_test.py)

import os
import time
import cv2   # OpenCV: our picture tool

import motors_and_sensors   # 🔦 + 🦷 the real sensor and servo live in here
import camera               # 📸 the real Pi Camera lives in here
from shape_detector import detect_shape        # 🕵️
from settings import load_settings             # ⚙️


# ----- 🦷 Test 1: The Servo -----
# Type any angle and watch the buckets slide there.
# 🎯 Use this with the Collector Builder to find the angle that puts
#    each bucket right under the drop. Then save those angles in Settings
#    (or in BUCKET_ANGLES in main.py)!
def test_servo():
    print("\n🦷 Servo test! First, the buckets go home to Recycle (0°).")
    try:
        motors_and_sensors.start_real_parts()
    except Exception as exc:
        print(f"⚠️ Could not start the Raspberry Pi servo: {exc}")
        print("   (Make sure you are running this on the Raspberry Pi with gpiozero installed!)")
        return

    try:
        motors_and_sensors.real_move_buckets(0, "Recycle")

        while True:
            try:
                answer = input("\nType an angle from -90 to 90 (or just press Enter to stop): ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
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
    finally:
        motors_and_sensors.stop_real_parts()


# ----- 🔦 Test 2: The Sensor -----
def test_sensor():
    print("\n🔦 Sensor test! Wave your hand through the beam 3 times.")
    try:
        motors_and_sensors.start_real_parts()
    except Exception as exc:
        print(f"⚠️ Could not start the Raspberry Pi sensor: {exc}")
        print("   (Make sure you are running this on the Raspberry Pi with gpiozero installed!)")
        return

    try:
        for wave in range(3):
            if not motors_and_sensors.real_wait_for_shape():
                break   # someone pressed Ctrl+C
            print(f"👋 Wave {wave + 1} of 3: I saw it!")
        print("✅ Sensor test done!")
        print('🤔 Did it say "I saw it" with NOTHING in the beam? Then the sensor')
        print("   might be wired backwards. Ask the coach for help!")
    finally:
        motors_and_sensors.stop_real_parts()


# ----- 📸 Test 3: The Camera -----
# Takes 3 photos, saves them in a real_photos/ folder, and asks the Detective
# what it sees. Put a shape in front of the dark cardboard wall first!
def test_camera():
    print("\n📸 Camera test! Put a shape in front of the camera.")
    cfg = load_settings()
    try:
        camera.start_real_camera()
    except Exception as exc:
        print(f"⚠️ Could not start the Raspberry Pi Camera: {exc}")
        print("   (Make sure you are running this on the Raspberry Pi with picamera2 installed!)")
        return

    try:
        try:
            input("Press Enter when the shape is ready... ")
        except (EOFError, KeyboardInterrupt):
            print()
            return

        os.makedirs("real_photos", exist_ok=True)
        pictures = camera.take_real_pictures(count=cfg.pictures_per_shape)
        for number, picture in enumerate(pictures, start=1):
            file_name = f"real_photos/photo_{time.strftime('%H%M%S')}_{number}.png"
            cv2.imwrite(file_name, picture)
            guess = detect_shape(picture, options=cfg.detector_options)
            print(f"💾 Saved {file_name}  🕵️ Detective says: {guess}")
        print("✅ Camera test done! Copy the real_photos folder to the laptop to look at them.")
    finally:
        camera.stop_real_camera()


# ----- 📋 The Menu -----
def main():
    while True:
        print("\n🧪 Which Raspberry Pi part do you want to test?")
        print("   1 = 🦷 Servo     2 = 🔦 Sensor     3 = 📸 Camera     0 = 🚪 Back / Quit")
        try:
            choice = input("Type 1, 2, 3, or 0: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if choice == "1":
            test_servo()
        elif choice == "2":
            test_sensor()
        elif choice == "3":
            test_camera()
        elif choice in ("0", "", "q", "Q", "quit", "exit"):
            print("👋 Done testing parts!")
            break
        else:
            print("🤷 Hmm, I only know 1, 2, 3, or 0. Try again!")


if __name__ == "__main__":
    main()

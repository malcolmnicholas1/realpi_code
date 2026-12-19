# 📸 camera.py: The Photographer of Our Sorting Machine!
#
# The Photographer takes 3 pictures of each shape on the belt.
# Then the Detective looks at each picture, and the Voter picks the winner.
#
# This file has TWO cameras:
#   💻 a PRETEND camera for Laptop Mode: it opens practice pictures from test_photos/
#   🍓 the REAL Pi Camera (at the bottom, added Dec 13 for Session 8)
# The LAPTOP_MODE switch in main.py picks which one to use.

import glob
import os
import random
import time
import cv2   # OpenCV: our picture tool

# ----- ⚙️ Photographer Settings -----
# How many pictures to take of each shape. 3 is good for voting!
PICTURES_PER_SHAPE = 3

# Where the practice pictures live. (This finds the test_photos folder
# right next to this file, so it works from any folder.)
PHOTO_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_photos")


# ----- 🎲 Pick a Pretend Shape -----
# On the real machine, the hopper drops a shape onto the belt.
# On the laptop, we pick a shape at random, like pulling one out of a bag!
# It gives back the shape's name, like "cube", "sphere", or "unknown".
def pick_pretend_shape():
    photos = glob.glob(os.path.join(PHOTO_FOLDER, "*.png"))
    # The shape's name is the start of the file name, like "cube" in "cube_big.png"
    names = set()
    for path in photos:
        names.add(os.path.basename(path).split("_")[0].replace(".png", ""))
    return random.choice(sorted(names))


# ----- 📸 Take Pictures -----
# Give it the pretend shape's name. It gives back a list of pictures,
# plus the photo names so we can see which practice photos it used.
def take_pictures(shape_name):
    # Find every practice photo of that shape, like cube_big, cube_small, cube_tilted.
    choices = sorted(glob.glob(os.path.join(PHOTO_FOLDER, shape_name + "*.png")))

    pictures = []
    photo_names = []
    for _ in range(PICTURES_PER_SHAPE):
        path = random.choice(choices)   # each picture can look a little different!
        pictures.append(cv2.imread(path))
        photo_names.append(os.path.basename(path))
    return pictures, photo_names


# ===================================================================
# 🍓 THE REAL PI CAMERA (Raspberry Pi only!)
# ===================================================================
# 🆕 Session 8: This only works on the Raspberry Pi with the camera plugged in.

# This starts out empty. start_real_camera() fills it in.
real_camera = None

# 🚀 Speed trick: small pictures! 320 x 240 is plenty for counting corners.
PICTURE_SIZE = (320, 240)


# ----- 🔌 Wake Up the Real Camera -----
# The Boss calls this ONE time, when the machine turns on.
def start_real_camera():
    global real_camera   # "global" means: fill in the empty one up above

    # picamera2 is the Pi Camera's tool. We bring it in HERE (not at the top)
    # so the laptop never needs it.
    from picamera2 import Picamera2

    real_camera = Picamera2()
    # "RGB888" gives pictures in the same color order OpenCV likes.
    settings = real_camera.create_preview_configuration(
        main={"size": PICTURE_SIZE, "format": "RGB888"})
    real_camera.configure(settings)
    real_camera.start()
    time.sleep(2)   # let the camera get used to the light, like blinking your eyes
    print("📸 Real Pi Camera is ready!")


# ----- 📸 Take Real Pictures -----
# Snaps 3 quick pictures of the shape riding past. Gives back a list of pictures.
def take_real_pictures():
    pictures = []
    for _ in range(PICTURES_PER_SHAPE):
        pictures.append(real_camera.capture_array())
        time.sleep(0.1)   # a tiny pause, so each picture is a little different
    return pictures


# ----- 🧪 Test Button -----
# This part only runs when you run camera.py by itself.
if __name__ == "__main__":
    shape = pick_pretend_shape()
    pictures, photo_names = take_pictures(shape)
    print(f"🎲 Pretend shape on the belt: {shape}")
    print(f"📸 Took {len(pictures)} pictures: {', '.join(photo_names)}")

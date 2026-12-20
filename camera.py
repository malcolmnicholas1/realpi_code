# 📸 camera.py: The Photographer of Our Sorting Machine!
#
# The Photographer takes 3 pictures of each shape on the belt.
# Then the Detective looks at each picture, and the Voter picks the winner.
#
# This file has TWO cameras:
#   🖼️ PRETEND camera (Test Photos): opens practice pictures from test_photos/
#   📸 REAL Pi Camera: snaps real pictures on the Raspberry Pi!
# Our 4 Modes in the Terminal UI (or main.py) pick which camera to use.

import glob
import os
import random
import sys
import time
import cv2   # OpenCV: our picture tool

# ----- ⚙️ Photographer Settings -----
# How many pictures to take of each shape. 3 is good for voting!
PICTURES_PER_SHAPE = 3


def find_photo_folder():
    """Find the test_photos folder whether running from the repo or pip install."""
    candidates = [
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_photos"),
        os.path.join(sys.prefix, "share", "realpi_code", "test_photos"),
        os.path.join(os.getcwd(), "test_photos"),
    ]
    for folder in candidates:
        if os.path.isdir(folder) and glob.glob(os.path.join(folder, "*.png")):
            return folder
    return candidates[0]


# Where the practice pictures live.
PHOTO_FOLDER = find_photo_folder()


# ----- 🎲 Pick a Pretend Shape -----
# On the real machine, the hopper drops a shape onto the belt.
# With Test Photos, we pick a shape at random, like pulling one out of a bag!
# It gives back the shape's name, like "cube", "sphere", "pyramid", or "unknown".
def pick_pretend_shape():
    folder = find_photo_folder()
    photos = glob.glob(os.path.join(folder, "*.png"))
    if not photos:
        raise FileNotFoundError(
            f"No practice .png photos found in {folder}! "
            "Put some shape photos (like cube_big.png) in test_photos/."
        )
    # The shape's name is the start of the file name, like "cube" in "cube_big.png"
    names = set()
    for path in photos:
        names.add(os.path.basename(path).split("_")[0].replace(".png", ""))
    return random.choice(sorted(names))


# ----- 📸 Take Pictures (Test Photos) -----
# Give it the pretend shape's name. It gives back a list of pictures,
# plus the photo names so we can see which practice photos it used.
def take_pictures(shape_name, count=None):
    num_pictures = PICTURES_PER_SHAPE if count is None else int(count)
    folder = find_photo_folder()
    # Find every practice photo of that shape, like cube_big, cube_small, cube_tilted.
    choices = sorted(glob.glob(os.path.join(folder, shape_name + "*.png")))
    if not choices:
        raise FileNotFoundError(
            f"No practice photos starting with '{shape_name}' found in {folder}!"
        )

    pictures = []
    photo_names = []
    for _ in range(num_pictures):
        path = random.choice(choices)   # each picture can look a little different!
        pictures.append(cv2.imread(path))
        photo_names.append(os.path.basename(path))
    return pictures, photo_names


# ===================================================================
# 🍓 THE REAL PI CAMERA (Raspberry Pi only!)
# ===================================================================
# This only works on the Raspberry Pi with the Pi Camera plugged in.

# This starts out empty. start_real_camera() fills it in.
real_camera = None

# 🚀 Speed trick: small pictures! 320 x 240 is plenty for counting corners.
PICTURE_SIZE = (320, 240)


# ----- 🔌 Wake Up the Real Camera -----
# The Boss calls this ONE time, when the machine turns on in a Real Camera mode.
def start_real_camera(silent=False):
    global real_camera   # "global" means: fill in the empty one up above

    if real_camera is not None:
        return

    # picamera2 is the Pi Camera's tool. We bring it in HERE (not at the top)
    # so a laptop never needs it.
    from picamera2 import Picamera2

    try:
        real_camera = Picamera2()
        # "RGB888" gives pictures in the same color order OpenCV likes.
        settings = real_camera.create_preview_configuration(
            main={"size": PICTURE_SIZE, "format": "RGB888"}
        )
        real_camera.configure(settings)
        real_camera.start()
        time.sleep(2)   # let the camera get used to the light, like blinking your eyes
    except Exception:
        stop_real_camera()
        raise

    if not silent:
        print("📸 Real Pi Camera is ready!")


# ----- 😴 Put the Real Camera to Sleep -----
# Called when the machine turns off so the Pi Camera is ready for next time.
def stop_real_camera():
    global real_camera
    if real_camera is not None:
        try:
            real_camera.stop()
        except Exception:
            pass
        try:
            real_camera.close()
        except Exception:
            pass
        real_camera = None


# ----- 📸 Take Real Pictures -----
# Snaps quick pictures of the shape riding past. Gives back a list of pictures.
def take_real_pictures(count=None):
    if real_camera is None:
        raise RuntimeError(
            "Real Pi Camera is not started yet! Call start_real_camera() first."
        )
    num_pictures = PICTURES_PER_SHAPE if count is None else int(count)
    pictures = []
    for index in range(num_pictures):
        pictures.append(real_camera.capture_array())
        if index + 1 < num_pictures:
            time.sleep(0.1)   # a tiny pause between photos, so each picture is a little different
    return pictures


# ----- 🧪 Test Button -----
# This part only runs when you run camera.py by itself.
if __name__ == "__main__":
    shape = pick_pretend_shape()
    pictures, photo_names = take_pictures(shape)
    print(f"🎲 Pretend shape on the belt: {shape}")
    print(f"📸 Took {len(pictures)} pictures: {', '.join(photo_names)}")

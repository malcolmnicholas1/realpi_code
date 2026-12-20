# 🕵️ shape_detector.py: The Detective of Our Sorting Machine!
#
# The Detective looks at ONE picture and figures out the shape.
# It does it in 4 steps:
#   1. 🖤⚪ Make the picture pure black and white
#   2. ✏️ Trace the outline of the white shape
#   3. 📐 Straighten the outline and count its corners
#   4. 🏷️ Name the shape:
#        3 corners ➡️ pyramid    4 corners ➡️ cube    round ➡️ sphere
#
# If there's no shape at all, it says "nothing" (so it goes to ♻️ Recycle).
# If it's a shape we don't know, it says "unknown" (also ♻️ Recycle).

import math
import cv2   # OpenCV: our picture tool

# ----- ⚙️ Detective Settings -----
# Shapes smaller than this many pixels are just specks of dust. Ignore them!
SMALLEST_SHAPE = 300

# Brightness cutoff for turning the picture black-and-white:
#   0      = Auto (Otsu) — automatically picks the best cutoff for the room's lighting!
#   1-254  = Manual cutoff (for example, 127)
BRIGHTNESS_THRESHOLD = 0

# In Auto mode, an empty dark background has almost no bright-vs-dark contrast.
# If the difference between the brightest and darkest pixel is smaller than this,
# we know there is no real shape in the picture.
MIN_CONTRAST = 35

# How fussy to be when straightening the outline.
# Bigger number = straighter lines = fewer corners.
STRAIGHTEN = 0.04

# How round something must be to count as a sphere (a perfect circle = 1.0).
ROUND_ENOUGH = 0.80

# 🆕 Clue 1 (Quick Win T-5): A cube's sides are all the same length.
# The long side can be at most this many times longer than the short side.
SQUARE_ENOUGH = 1.25

# 🆕 Clue 2 (Quick Win T-5): A sphere fills up its whole "hula hoop"
# (the smallest circle that fits around it). A hexagon leaves gaps!
FILLS_HOOP = 0.90


# ----- 🕵️ The Detective -----
# Give it a picture (and optional custom settings). It gives back "cube",
# "sphere", "pyramid", "nothing", or "unknown".
def detect_shape(picture, options=None):
    if picture is None:
        return "nothing"

    opts = options or {}
    smallest_shape = opts.get("smallest_shape", SMALLEST_SHAPE)
    brightness_threshold = opts.get("brightness_threshold", BRIGHTNESS_THRESHOLD)
    straighten = opts.get("straighten", STRAIGHTEN)
    round_enough = opts.get("round_enough", ROUND_ENOUGH)
    square_enough = opts.get("square_enough", SQUARE_ENOUGH)
    fills_hoop = opts.get("fills_hoop", FILLS_HOOP)

    # Step 1: 🖤⚪ Make it gray, gently blur out tiny camera specks, then turn
    #         it into pure black and white.
    if picture.ndim == 3:
        gray = cv2.cvtColor(picture, cv2.COLOR_BGR2GRAY)
    else:
        gray = picture
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)

    if brightness_threshold <= 0:
        # Auto mode (Otsu): picks a smart cutoff for whatever lighting is in the room!
        min_val, max_val, _, _ = cv2.minMaxLoc(blurred)
        if max_val - min_val < MIN_CONTRAST:
            return "nothing"   # empty/flat background, no shape here
        _, black_and_white = cv2.threshold(
            blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
        )
    else:
        # Manual mode: anything brighter than brightness_threshold becomes white (255).
        _, black_and_white = cv2.threshold(
            blurred, brightness_threshold, 255, cv2.THRESH_BINARY
        )

    # Step 2: ✏️ Trace the outlines of all the white blobs.
    outlines, _ = cv2.findContours(black_and_white, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if len(outlines) == 0:
        return "nothing"

    #         Pick the BIGGEST outline. That's our shape!
    biggest = max(outlines, key=cv2.contourArea)
    area = cv2.contourArea(biggest)
    if area < smallest_shape:
        return "nothing"   # just a speck, not a real shape

    # Step 3: 📐 Straighten the wiggly outline into straight lines,
    #         then count the corners.
    around = cv2.arcLength(biggest, True)   # the distance all the way around
    if around == 0:
        return "nothing"
    straight = cv2.approxPolyDP(biggest, straighten * around, True)
    corners = len(straight)

    # Step 4: 🏷️ Name the shape!
    if corners == 3:
        return "pyramid"
    if corners == 4:
        # 🆕 Clue 1: Is it a SQUARE, or a long rectangle?
        #    Measure the box that fits tightly around it (even if it's tilted).
        _, (width, height), _ = cv2.minAreaRect(biggest)
        long_side = max(width, height)
        short_side = min(width, height)
        if short_side > 0 and long_side <= square_enough * short_side:
            return "cube"
        return "unknown"   # a long rectangle (maybe a cylinder!) ➡️ ♻️ Recycle

    #         Lots of corners? Check how ROUND it is.
    #         (This roundness math gives 1.0 for a perfect circle.)
    roundness = 4 * math.pi * area / (around * around)

    # 🆕 Clue 2: Does it fill its hula hoop?
    #    Find the smallest circle that fits around the shape, then check
    #    how much of that circle the shape fills up.
    _, radius = cv2.minEnclosingCircle(biggest)
    hoop_area = math.pi * radius * radius
    fills = area / hoop_area if hoop_area > 0 else 0

    if roundness > round_enough and fills > fills_hoop:
        return "sphere"

    return "unknown"   # a shape we don't know ➡️ ♻️ Recycle


# ----- 🧪 Test Button -----
# This part only runs when you run shape_detector.py by itself.
# It shows the Detective every practice photo and checks its answers!
if __name__ == "__main__":
    import glob
    import os
    from camera import find_photo_folder

    folder = find_photo_folder()
    photos = sorted(glob.glob(os.path.join(folder, "*.png")))
    if not photos:
        print(f"🤷 No .png practice photos found in {folder}!")
    else:
        right = 0
        for path in photos:
            name = os.path.basename(path)
            # The right answer is the start of the file name, like "cube" in "cube_big.png"
            answer = name.split("_")[0].replace(".png", "")
            guess = detect_shape(cv2.imread(path))
            if guess == answer:
                right = right + 1
                mark = "✅"
            else:
                mark = "❌"
            print(f"{mark} {name:28}  Detective says: {guess}")

        print(f"\n🕵️ The Detective got {right} out of {len(photos)} right!")

"""Unit tests for shape_detector.py (practice photos + real-world lighting simulations)."""

import glob
import os

import cv2
import numpy as np
import pytest

from camera import find_photo_folder
from shape_detector import detect_shape


def _practice_photos():
    folder = find_photo_folder()
    paths = sorted(glob.glob(os.path.join(folder, "*.png")))
    return [
        (os.path.basename(path), path, os.path.basename(path).split("_")[0].replace(".png", ""))
        for path in paths
    ]


@pytest.mark.parametrize("name, path, expected", _practice_photos())
def test_practice_photos_auto_otsu(name, path, expected):
    image = cv2.imread(path)
    assert image is not None, f"Failed to read {name}"
    assert detect_shape(image, options={"brightness_threshold": 0}) == expected


@pytest.mark.parametrize("name, path, expected", _practice_photos())
def test_practice_photos_manual_threshold(name, path, expected):
    image = cv2.imread(path)
    assert image is not None, f"Failed to read {name}"
    assert detect_shape(image, options={"brightness_threshold": 127}) == expected


def test_none_image_returns_nothing():
    assert detect_shape(None) == "nothing"


def test_empty_black_and_noisy_dark_background_return_nothing():
    blank = np.zeros((240, 320, 3), dtype=np.uint8)
    assert detect_shape(blank) == "nothing"

    # Simulated dark cardboard background with mild camera grain (pixels 15..35)
    rng = np.random.default_rng(42)
    noisy_dark = rng.integers(15, 36, size=(240, 320, 3), dtype=np.uint8)
    assert detect_shape(noisy_dark) == "nothing"


def test_tiny_dust_speck_is_ignored():
    image = np.zeros((240, 320, 3), dtype=np.uint8)
    cv2.rectangle(image, (100, 100), (108, 108), (255, 255, 255), -1)  # ~64 px < 300
    assert detect_shape(image) == "nothing"


def test_dim_noisy_lighting_detected_with_auto_otsu():
    """Dim shapes (brightness 110 on background 25) should still be detected in Auto Otsu mode."""
    rng = np.random.default_rng(7)

    def make_scene(draw_fn):
        bg = rng.integers(20, 31, size=(240, 320, 3), dtype=np.uint8)
        draw_fn(bg)
        return bg

    cube_img = make_scene(lambda img: cv2.rectangle(img, (110, 70), (210, 170), (110, 110, 110), -1))
    sphere_img = make_scene(lambda img: cv2.circle(img, (160, 120), 55, (110, 110, 110), -1))
    triangle = np.array([[160, 50], [95, 185], [225, 185]], dtype=np.int32)
    pyramid_img = make_scene(lambda img: cv2.fillPoly(img, [triangle], (110, 110, 110)))

    assert detect_shape(cube_img) == "cube"
    assert detect_shape(sphere_img) == "sphere"
    assert detect_shape(pyramid_img) == "pyramid"

    # Manual threshold 127 would miss a brightness-110 shape, confirming Otsu adapts
    assert detect_shape(cube_img, options={"brightness_threshold": 127}) == "nothing"


def test_grayscale_2d_input_supported():
    gray = np.zeros((240, 320), dtype=np.uint8)
    cv2.circle(gray, (160, 120), 55, 240, -1)
    assert detect_shape(gray) == "sphere"

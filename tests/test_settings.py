"""Unit tests for settings.py."""

import pytest

from settings import MachineSettings, load_settings, reset_settings, save_settings


def test_default_settings():
    cfg = MachineSettings()
    assert cfg.mode_number == 4
    assert cfg.mode_key == "full-machine"
    assert cfg.brightness_threshold == 0
    assert cfg.detector_options["brightness_threshold"] == 0


@pytest.mark.parametrize(
    "arg, expected_number, expected_camera, expected_parts",
    [
        (1, 1, False, False),
        ("laptop", 1, False, False),
        ("full-practice", 1, False, False),
        (2, 2, False, True),
        ("buckets", 2, False, True),
        (3, 3, True, False),
        ("camera", 3, True, False),
        (4, 4, True, True),
        ("pi", 4, True, True),
    ],
)
def test_set_mode_variants(arg, expected_number, expected_camera, expected_parts):
    cfg = MachineSettings()
    cfg.set_mode(arg)
    assert cfg.mode_number == expected_number
    assert cfg.use_real_camera is expected_camera
    assert cfg.use_real_parts is expected_parts


def test_set_mode_invalid_raises():
    cfg = MachineSettings()
    with pytest.raises(ValueError):
        cfg.set_mode("not-a-mode")
    with pytest.raises(ValueError):
        cfg.set_mode(99)


def test_set_value_validation():
    cfg = MachineSettings()
    cfg.set_value("cube_angle", "-60")
    assert cfg.cube_angle == -60

    cfg.set_value("brightness_threshold", "127")
    assert cfg.brightness_threshold == 127

    with pytest.raises(ValueError):
        cfg.set_value("cube_angle", 120)
    with pytest.raises(ValueError):
        cfg.set_value("brightness_threshold", 255)
    with pytest.raises(ValueError):
        cfg.set_value("travel_time", "fast")
    with pytest.raises(ValueError):
        cfg.set_value("unknown_field", 1)


def test_save_load_and_reset_round_trip(tmp_path):
    settings_file = tmp_path / "settings.json"

    cfg = MachineSettings()
    cfg.set_mode(1)
    cfg.set_value("cube_angle", -30)
    cfg.set_value("brightness_threshold", 140)
    cfg.sound_enabled = False
    save_settings(cfg, path=str(settings_file))

    loaded = load_settings(path=str(settings_file))
    assert loaded.mode_number == 1
    assert loaded.cube_angle == -30
    assert loaded.brightness_threshold == 140
    assert loaded.sound_enabled is False

    reset = reset_settings(path=str(settings_file))
    assert reset.mode_number == 4
    assert reset.brightness_threshold == 0
    assert load_settings(path=str(settings_file)).cube_angle == -45


def test_load_corrupt_json_falls_back_to_defaults(tmp_path):
    bad_file = tmp_path / "broken.json"
    bad_file.write_text("{not valid json", encoding="utf-8")

    loaded = load_settings(path=str(bad_file))
    assert loaded == MachineSettings()

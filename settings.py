# ⚙️ settings.py: The Settings Notebook of Our Sorting Machine!
#
# This file remembers all our machine settings (which Mode we are in,
# servo angles, timings, sound on/off, and Detective clues) and saves
# them to settings.json so they stay saved next time you start the Pi!

from dataclasses import asdict, dataclass
import json
import os


# ----- 🎮 The 4 Kid-Friendly Operating Modes -----
# Two simple switches combine into 4 super-clear modes:
#   Switch 1: Where do pictures come from? (Test Photos vs. Real Pi Camera)
#   Switch 2: What controls the buckets?   (Pretend Light & Beep vs. Real Servo & Sensor)
MODES = [
    {
        "number": 1,
        "key": "full-practice",
        "emoji": "🧪",
        "name": "Mode 1: Full Practice",
        "short_name": "Full Practice",
        "use_real_camera": False,
        "use_real_parts": False,
        "camera_label": "🖼️ Test Photos",
        "parts_label": "💡 Pretend Light & Beep",
        "description": "Uses practice photos and flashes a bright color light + beep! Works on any laptop or Pi.",
    },
    {
        "number": 2,
        "key": "test-buckets",
        "emoji": "🤖",
        "name": "Mode 2: Test the Buckets",
        "short_name": "Test the Buckets",
        "use_real_camera": False,
        "use_real_parts": True,
        "camera_label": "🖼️ Test Photos",
        "parts_label": "🍓 Real Servo & Sensor",
        "description": "Uses practice photos, but moves the REAL servo and buckets on the Pi!",
    },
    {
        "number": 3,
        "key": "test-camera",
        "emoji": "📸",
        "name": "Mode 3: Test the Camera",
        "short_name": "Test the Camera",
        "use_real_camera": True,
        "use_real_parts": False,
        "camera_label": "📸 Real Pi Camera",
        "parts_label": "💡 Pretend Light & Beep",
        "description": "Snaps REAL pictures from the Pi Camera, and flashes a light + beep instead of moving the servo!",
    },
    {
        "number": 4,
        "key": "full-machine",
        "emoji": "🚀",
        "name": "Mode 4: Full Machine",
        "short_name": "Full Machine",
        "use_real_camera": True,
        "use_real_parts": True,
        "camera_label": "📸 Real Pi Camera",
        "parts_label": "🍓 Real Servo & Sensor",
        "description": "The REAL sorting machine! Real Pi Camera + real sensor and servo buckets!",
    },
]

# Helpful shortcuts so CLI flags or menus can look up modes by number or name
MODE_BY_KEY = {m["key"]: m for m in MODES}
MODE_BY_NUMBER = {m["number"]: m for m in MODES}
MODE_BY_SWITCHES = {(m["use_real_camera"], m["use_real_parts"]): m for m in MODES}

# Validation rules: (min_value, max_value, value_type, kid-friendly label)
FIELD_LIMITS = {
    "recycle_angle": (-90, 90, int, "Recycle (home) angle in degrees"),
    "cube_angle": (-90, 90, int, "Cube bucket angle in degrees"),
    "sphere_angle": (-90, 90, int, "Sphere bucket angle in degrees"),
    "pyramid_angle": (-90, 90, int, "Pyramid bucket angle in degrees"),
    "travel_time": (0.0, 30.0, float, "Belt travel time in seconds"),
    "bucket_hold_time": (0.0, 30.0, float, "Bucket hold time in seconds"),
    "pictures_per_shape": (1, 15, int, "Pictures taken per shape"),
    "smallest_shape": (10, 50000, int, "Smallest shape area (pixels)"),
    "brightness_threshold": (0, 254, int, "Brightness threshold (0 = Auto Otsu, 1-254 = manual)"),
    "straighten": (0.005, 0.25, float, "Outline straighten factor"),
    "square_enough": (1.0, 3.0, float, "Max cube length-to-width ratio"),
    "round_enough": (0.1, 1.0, float, "Min sphere roundness (0.1 to 1.0)"),
    "fills_hoop": (0.1, 1.0, float, "Min hula-hoop fill (0.1 to 1.0)"),
}


def default_settings_path():
    """Find the best place to save settings.json.

    When running from the cloned project folder, save right next to main.py.
    When installed into read-only site-packages, save in ~/.config/realpi_code/.
    """
    module_dir = os.path.dirname(os.path.abspath(__file__))
    in_site_packages = "site-packages" in module_dir or "dist-packages" in module_dir
    if not in_site_packages and os.access(module_dir, os.W_OK):
        return os.path.join(module_dir, "settings.json")

    config_dir = os.path.join(os.path.expanduser("~"), ".config", "realpi_code")
    return os.path.join(config_dir, "settings.json")


@dataclass
class MachineSettings:
    # 🎮 Operating Mode Switches (default: Mode 4 — Full Machine on the Pi)
    use_real_camera: bool = True
    use_real_parts: bool = True
    sound_enabled: bool = True

    # 🦷 Bucket Slider Angles (in degrees, from -90 to 90)
    recycle_angle: int = 0
    cube_angle: int = -45
    sphere_angle: int = 45
    pyramid_angle: int = 90

    # ⏱️ Belt & Bucket Timing (in seconds)
    travel_time: float = 2.0
    bucket_hold_time: float = 1.0

    # 📸 Camera Settings
    pictures_per_shape: int = 3

    # 🕵️ Detective Settings (Advanced)
    smallest_shape: int = 300
    brightness_threshold: int = 0   # 0 = Auto (Otsu), or 1-254 for a manual cutoff
    straighten: float = 0.04
    square_enough: float = 1.25
    round_enough: float = 0.80
    fills_hoop: float = 0.90

    @property
    def mode_info(self):
        """Return the friendly info dictionary for the current (camera, parts) mode."""
        return MODE_BY_SWITCHES[(bool(self.use_real_camera), bool(self.use_real_parts))]

    @property
    def mode_key(self):
        return self.mode_info["key"]

    @property
    def mode_number(self):
        return self.mode_info["number"]

    @property
    def bucket_angles(self):
        return {
            "cube": self.cube_angle,
            "sphere": self.sphere_angle,
            "pyramid": self.pyramid_angle,
        }

    @property
    def detector_options(self):
        return {
            "smallest_shape": self.smallest_shape,
            "brightness_threshold": self.brightness_threshold,
            "straighten": self.straighten,
            "square_enough": self.square_enough,
            "round_enough": self.round_enough,
            "fills_hoop": self.fills_hoop,
        }

    def set_mode(self, mode):
        """Pick one of the 4 modes by number (1-4) or key ('full-practice', etc.)."""
        if isinstance(mode, int) and mode in MODE_BY_NUMBER:
            chosen = MODE_BY_NUMBER[mode]
        elif isinstance(mode, str):
            cleaned = mode.strip().lower()
            aliases = {
                "1": "full-practice",
                "laptop": "full-practice",
                "practice": "full-practice",
                "2": "test-buckets",
                "buckets": "test-buckets",
                "servo": "test-buckets",
                "3": "test-camera",
                "camera": "test-camera",
                "4": "full-machine",
                "pi": "full-machine",
                "real": "full-machine",
            }
            key = aliases.get(cleaned, cleaned)
            if key not in MODE_BY_KEY:
                raise ValueError(f"Unknown mode: {mode!r}")
            chosen = MODE_BY_KEY[key]
        else:
            raise ValueError(f"Unknown mode: {mode!r}")

        self.use_real_camera = chosen["use_real_camera"]
        self.use_real_parts = chosen["use_real_parts"]

    def set_value(self, field_name, raw_value):
        """Validate and update a single setting by name."""
        if field_name in ("use_real_camera", "use_real_parts", "sound_enabled"):
            setattr(self, field_name, bool(raw_value))
            return

        if field_name not in FIELD_LIMITS:
            raise ValueError(f"Unknown setting: {field_name}")

        min_val, max_val, cast_type, label = FIELD_LIMITS[field_name]
        try:
            value = cast_type(raw_value)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{label} must be a number.") from exc

        if value < min_val or value > max_val:
            raise ValueError(f"{label} must be between {min_val} and {max_val}.")

        setattr(self, field_name, value)

    def to_dict(self):
        return asdict(self)


def load_settings(path=None):
    """Load saved settings from settings.json (or start with defaults)."""
    settings_path = path or default_settings_path()
    cfg = MachineSettings()
    if not os.path.exists(settings_path):
        return cfg

    try:
        with open(settings_path, "r", encoding="utf-8") as handle:
            saved = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return cfg

    if not isinstance(saved, dict):
        return cfg

    for key, value in saved.items():
        try:
            cfg.set_value(key, value)
        except ValueError:
            # Ignore invalid or outdated entries and keep the safe default
            pass
    return cfg


def save_settings(cfg, path=None):
    """Save settings cleanly to settings.json."""
    settings_path = path or default_settings_path()
    folder = os.path.dirname(os.path.abspath(settings_path))
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(settings_path, "w", encoding="utf-8") as handle:
        json.dump(cfg.to_dict(), handle, indent=2)
        handle.write("\n")
    return settings_path


def reset_settings(path=None):
    """Reset all settings back to factory defaults and save."""
    cfg = MachineSettings()
    save_settings(cfg, path=path)
    return cfg

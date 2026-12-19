#!/usr/bin/env bash
# 🍓 install_pi.sh — One-step installer for our Raspberry Pi Shape-Sorting Machine!
#
# Run this on the Raspberry Pi after cloning the git repo:
#   chmod +x install_pi.sh
#   ./install_pi.sh

set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="${APP_DIR}/.venv"

echo "🤖 Setting up the RealPi Shape-Sorting Machine..."
echo "📁 Project folder: ${APP_DIR}"
echo ""

# 1. Install Raspberry Pi system packages via apt
#    (picamera2, opencv, gpiozero, and rich work best from Raspberry Pi OS apt!)
echo "📦 Step 1 of 4: Installing Raspberry Pi system packages..."
if command -v apt-get >/dev/null 2>&1; then
    sudo apt-get update
    sudo apt-get install -y \
        git \
        python3 \
        python3-venv \
        python3-pip \
        python3-setuptools \
        python3-opencv \
        python3-gpiozero \
        python3-picamera2 \
        python3-rich
    # Raspberry Pi 5 uses lgpio for GPIO; install it if available without failing on older OSes
    sudo apt-get install -y python3-rpi-lgpio >/dev/null 2>&1 || true
else
    echo "⚠️  apt-get was not found — skipping Raspberry Pi system package install."
    echo "    (If you are on a laptop, run: pip install -e '.[laptop]')"
fi

echo ""

# 2. Create a virtual environment that can still see the Pi's system libraries
echo "🐍 Step 2 of 4: Creating Python virtual environment (.venv)..."
python3 -m venv --system-site-packages "${VENV_DIR}"

echo ""

# 3. Install our sorting machine in editable mode so edits to the .py files work right away!
echo "⚙️  Step 3 of 4: Installing RealPi commands (realpi-sort & realpi-test)..."
"${VENV_DIR}/bin/pip" install --no-build-isolation --no-deps -e "${APP_DIR}"

echo ""

# 4. Quick sanity check that core modules import cleanly
echo "🧪 Step 4 of 4: Checking that everything installed properly..."
"${VENV_DIR}/bin/python" -c "
import cv2, rich
import main, camera, shape_detector, voter, motors_and_sensors, pi_parts_test, settings, tui
print('✅ Core Python modules and OpenCV + Rich loaded cleanly!')
"

echo ""
echo "🎉 All done! Here is how to start the sorting machine:"
echo ""
echo "   source .venv/bin/activate"
echo "   realpi-sort            # Launch the sorting machine Terminal UI!"
echo "   realpi-sort --laptop   # Launch in Mode 1 (Full Practice Mode, no parts needed)"
echo "   realpi-test            # Test the servo, sensor, and camera one at a time"
echo ""
echo "💡 Tip: Whenever new code is pushed to GitHub, grab updates with:"
echo "   git pull"

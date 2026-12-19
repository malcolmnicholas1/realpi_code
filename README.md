# 🤖 RealPi Shape-Sorting Machine!

Welcome to our Destination Imagination Sorting Machine! 🎉

This is the Python app that runs on our **Raspberry Pi** (a tiny computer!). It uses a camera to look at shapes riding down a belt — **cubes** 🧊, **spheres** ⚽, and **pyramids** 🔺 — figures out which shape each one is, and slides the right bucket under the drop to catch it!

It also comes with a colorful **Terminal Control Panel** where you can switch modes, change settings without editing code, and watch every step happen **live**!

---

## 🎮 The 4 Modes — Test One Piece at a Time!

Instead of having to hook up EVERYTHING at once, our sorting machine has **4 easy modes** so you can test one piece at a time!

| Mode | Name | 📸 Where Pictures Come From | 🦷 How Buckets Work | Best Time to Use It |
| --- | --- | --- | --- | --- |
| **1** | 🧪 **Full Practice** | 🖼️ Practice photos (`test_photos/`) | 💡 **Pretend!** Flashes a bright color light + plays beeps | Practicing on a laptop or Pi with NO parts plugged in! |
| **2** | 🤖 **Test the Buckets** | 🖼️ Practice photos (`test_photos/`) | 🍓 **Real Servo & Sensor!** Slides the real buckets | Testing your servo angles & rack using known test photos before the camera is ready! |
| **3** | 📸 **Test the Camera** | 📸 **Real Pi Camera!** | 💡 **Pretend!** Flashes a bright color light + plays beeps | Checking camera lighting and shape detection without moving the servo! |
| **4** | 🚀 **Full Machine** | 📸 **Real Pi Camera!** | 🍓 **Real Servo & Sensor!** Slides the real buckets | Running the REAL sorting machine! |

### 💡 How the Pretend Light & Beep Work (Modes 1 & 3)

When you're in a Pretend Buckets mode, the terminal flashes a giant colored light and beeps so you can tell which bucket won from across the table:

- 🟦 **Cube** → Bright **Cyan** flash + **1 beep**
- 🟢 **Sphere** → Bright **Green** flash + **2 beeps**
- 🟡 **Pyramid** → Bright **Yellow** flash + **3 beeps**
- 🟣 **Recycle** *(unknown or tie)* → Bright **Magenta** flash + **1 beep**

*(Working in a quiet classroom? Press **`M`** on the live dashboard — or toggle Sound in Settings — to mute the beeps!)*

---

## 🚀 How the Machine Works

Our code is like a team of 5 helpers working together, one after the other:

```text
🔦 Sensor  ➡️  📸 Photographer  ➡️  🕵️ Detective  ➡️  🗳️ Voter  ➡️  🦷 Bucket Slider
```

1. **🔦 The Sensor ("Hey, a shape is coming!")** — A light beam watches the belt. When a shape breaks the beam, the machine wakes up! *(In Pretend modes, YOU press `Space` or `Enter` to send a shape!)*
2. **📸 The Photographer ("Say cheese!")** — Snaps **3 quick pictures** of the shape (from the real Pi Camera or from `test_photos/`).
3. **🕵️ The Detective ("Hmm, what shape is this?")** — Looks at each picture one by one:
   - Turns the picture into pure black and white so the shape stands out.
   - Traces the outline of the biggest white shape (ignoring tiny specks of dust!).
   - Straightens the outline and counts the corners:
     - **3 corners** ➡️ **pyramid** 🔺
     - **4 corners** (all sides about the same length, like a square!) ➡️ **cube** 🧊
     - **Super round** (fills up its "hula hoop" circle!) ➡️ **sphere** ⚽
     - **Something else or nothing there?** ➡️ Sends it to **♻️ Recycle** to try again!
4. **🗳️ The Voter ("Let's count the votes!")** — Counts the Detective's 3 guesses. Whichever shape gets at least **2 out of 3 votes** wins! If it's a tie, the shape goes to **♻️ Recycle**.
5. **🦷 The Bucket Slider ("Catch!")** — Turns the servo to slide the winning bucket under the drop (or flashes the pretend color light + beep!), waits for the shape to fall in, then slides back home to **♻️ Recycle** (`0°`).

---

## 🍓 Install on the Raspberry Pi (from GitHub)

### Recommended Install (Best for Editing & Tweaking!)

This clones the repo and runs our one-step installer script (`install_pi.sh`), which installs the Pi's camera, GPIO, OpenCV, and terminal UI libraries cleanly:

```bash
git clone https://github.com/malcolmnicholas1/realpi_code.git
cd realpi_code
./install_pi.sh
```

Then turn on the app's Python environment and launch the Terminal Control Panel:

```bash
source .venv/bin/activate
realpi-sort
```

Whenever new changes are pushed to GitHub, grab the latest version on the Pi with:

```bash
cd realpi_code
git pull
```



---

## 💻 Practice on a Laptop (No Raspberry Pi Needed!)

The repo already includes practice shape photos in `test_photos/`, so you can run Mode 1 right away on a laptop:

```bash
git clone https://github.com/malcolmnicholas1/realpi_code.git
cd realpi_code
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[laptop]"
realpi-sort --laptop
```

---

## ✏️ How to Edit Code on a Laptop & Update the Raspberry Pi!

When the team wants to change the code, we edit and test on a **laptop** first, send the new code up to **GitHub**, and then grab it onto the **Raspberry Pi**:

```text
💻 1. Pull & Edit on Laptop  ➡️  🧪 2. Test It  ➡️  ☁️ 3. Push to GitHub  ➡️  🍓 4. Pull on the Pi!
```

### 💻 Step 1: Grab the Latest Code & Edit (on the Laptop)

1. Open a terminal, go into the `realpi_code` folder, and grab the newest code before making changes:
   ```bash
   cd realpi_code
   git pull
   ```
2. Open the file you want to edit (for example, `shape_detector.py`, `voter.py`, or `main.py`) in your code editor, make your changes, and **save the file**!

### 🧪 Step 2: Test Your Changes (on the Laptop)

Always test on the laptop before sending code to GitHub so we know there are no typos or crashes:

```bash
source .venv/bin/activate
python3 shape_detector.py   # Quiz the Detective on all practice photos
python3 voter.py            # Test the Voter
realpi-sort --laptop        # Try the full app in Mode 1 (Full Practice)!
```

### ☁️ Step 3: Push Your Changes to GitHub (on the Laptop)

Once everything works, send your changes up to GitHub so the Raspberry Pi can download them:

```bash
git status                              # See which files you changed
git add -A                              # Pack up all your changes
git commit -m "Describe what you fixed" # Write a short note about what you did
git push                                # Send it up to GitHub!
```

> 💡 **Good commit messages** tell your teammates what changed, like `"Make cube detection work better"` or `"Add new pyramid test photo"`.

### 🍓 Step 4: Update the Code on the Raspberry Pi!

Now walk over to the Raspberry Pi (or connect to it over SSH) and download the new code:

- **If you installed the Recommended Way (`./install_pi.sh`):**
  ```bash
  cd realpi_code
  git pull
  source .venv/bin/activate
  realpi-sort
  ```
  🎉 **That's it!** Because `install_pi.sh` sets up an *editable* install, `git pull` updates your code right away! *(If someone added a brand-new `.py` file or changed `pyproject.toml`, run `./install_pi.sh` once more after `git pull`.)*

  > 🛡️ **Good news about your Pi settings:** Your saved angles and timings live in `settings.json`, which git ignores — so running `git pull` will **never** erase your calibrated servo angles on the Pi!

  > 🛟 **If `git pull` says "local changes would be overwritten":** Someone probably edited a file directly on the Pi. Run `git status` to check, and if you want to throw away those test edits on the Pi and match GitHub, run `git checkout -- .` and then `git pull` again.

- **If you installed with Option B (Direct `pip install git+https://...`):**
  ```bash
  source ~/realpi-venv/bin/activate
  pip install --no-build-isolation --no-deps --upgrade --force-reinstall \
      git+https://github.com/malcolmnicholas1/realpi_code.git
  realpi-sort
  ```

---

## 🖥️ Using the Terminal Control Panel

Run `realpi-sort` (or `python3 main.py`) to open the colorful control panel:

- **Main Menu**:
  - **`S`** — ▶️ Start the Sorting Machine (opens the **Live Dashboard**!)
  - **`1` / `2` / `3` / `4`** — 🎮 Instantly switch between the 4 Operating Modes
  - **`C`** — ⚙️ Open **Settings** (change modes, sound on/off, bucket angles, belt timing, pictures per shape, and Advanced Detective clues — all saved automatically to `settings.json`!)
  - **`T`** — 🧪 Launch the **Raspberry Pi Parts Tester** (Servo, Sensor, Camera)
  - **`Q`** — 🚪 Quit
- **Live Dashboard Controls** *(while the machine is running)*:
  - **`Space` / `Enter`** — Send the next shape (in Mode 1, Mode 3, or as a manual test trigger in Mode 2!)
  - **`M`** — Mute / unmute pretend beeps
  - **`R`** — Reset the scoreboard back to zero
  - **`Q`** or **`Ctrl+C`** — Stop safely and return to the Main Menu

### Useful Command-Line Shortcuts

```bash
realpi-sort                  # Open the Terminal Control Panel
realpi-sort --laptop         # Open in Mode 1 (Full Practice)
realpi-sort --mode 2         # Open in Mode 2 (Test the Buckets)
realpi-sort --mode 3         # Open in Mode 3 (Test the Camera)
realpi-sort --pi             # Open in Mode 4 (Full Machine)
realpi-sort --start          # Jump straight into the Live Dashboard
realpi-sort --plain          # Simple scrolling text mode (no fancy UI)
realpi-test                  # Run the Raspberry Pi Parts Tester directly
```

---

## 🔌 Wiring Up the Raspberry Pi

> ⚠️ **Safety First!** Always turn off and **unplug** the Raspberry Pi before plugging in or moving any wires! Ask a coach or grown-up to double-check your wires before turning it back on.

| Part | Where It Plugs In | Notes |
| --- | --- | --- |
| 🔦 **Break-beam sensor** (signal wire) | **GPIO 17** (Physical Pin 11) | Works like a button: blocked beam = pressed! |
| 🦷 **Bucket servo** (signal wire) | **GPIO 18** (Physical Pin 12) | Turns from `-90°` (left) to `90°` (right). Works with SG90 and MG90S servos. |
| 📸 **Pi Camera** | Camera port on the Pi | Uses `picamera2` to take `320×240` pictures. |

---

## 📁 Meet the Files (Our Coding Team!)

| File | Team Member | What It Does |
| --- | --- | --- |
| `main.py` | 👑 **The Boss** | Runs the sorting pipeline, handles the 4 modes, and starts the Terminal UI. |
| `tui.py` | 🖥️ **Control Panel** | Draws the colorful menus, settings editor, flashing light, servo track, and live scoreboard! |
| `settings.py` | ⚙️ **Settings Notebook** | Checks and saves all your angles, timings, mode, and Detective settings in `settings.json`. |
| `motors_and_sensors.py` | 👂✋ **The Ears & Hands** | Talks to the break-beam sensor & servo on the Pi, and runs the Pretend Light & Beep simulator! |
| `camera.py` | 📸 **The Photographer** | Takes real pictures with the Pi Camera or opens practice pictures from `test_photos/`. |
| `shape_detector.py` | 🕵️ **The Detective** | Uses OpenCV to trace a shape and guess if it's a cube, sphere, or pyramid. |
| `voter.py` | 🗳️ **The Voter** | Counts the guesses and picks the winner (or `"recycle"` if it's a tie). |
| `pi_parts_test.py` | 🧪 **The Parts Tester** | Lets you test the servo, sensor, and camera one at a time on the Raspberry Pi! |
| `install_pi.sh` | 🍓 **Pi Installer** | One-step setup script for the Raspberry Pi! |
| `test_photos/` | 🖼️ **Practice Album** | Built-in test PNGs of cubes, spheres, pyramids, and an unknown rectangle. |

---

## 🧩 Test One Helper by Itself

Some files have their own built-in "Test Button" at the bottom so you can run them all by themselves:

```bash
python3 voter.py           # Test counting votes on pretend guesses
python3 shape_detector.py  # Quiz the Detective on all photos in test_photos/
python3 camera.py          # Pick a random pretend shape from test_photos/
realpi-test                # Test the real Raspberry Pi servo, sensor, or camera
```

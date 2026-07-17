# Dobot Arm Control Center

An industrial-grade desktop control suite for Dobot-class robotic arms — built with Python, CustomTkinter, and OpenCV. Designed to feel like factory-floor software (ABB RobotStudio / UR PolyScope / Dobot Studio class), not a beginner Tkinter app.

![Status](https://img.shields.io/badge/status-active-brightgreen) ![Python](https://img.shields.io/badge/python-3.12%2B-blue) ![License](https://img.shields.io/badge/license-MIT-lightgrey)

---

## Overview

Dobot Arm Control Center is a modular, multi-threaded desktop application for operating, monitoring, and calibrating a Dobot Magician-class robotic arm alongside a live vision feed. It combines:

- A dark, industrial-themed dashboard UI (CustomTkinter)
- Threaded serial communication with automatic reconnect
- A live OpenCV camera feed with snapshot/recording and pixel-to-robot calibration
- Full jog and Cartesian movement control with speed/acceleration/rotation/grip tuning
- Durable CSV command history with undo/redo, search, and export
- A rotating-file + in-app live log console

---

## Features

| Category | Capabilities |
|---|---|
| **Dashboard** | Live connection/robot/camera status, coordinates, system health, recent commands |
| **Robot Control** | Port scan/connect/reconnect, jog pad, Home/Pick/Place/Reset/Stop, Emergency Stop |
| **Sliders** | Speed, Acceleration, Rotation, Grip Force — all live-applied |
| **Camera** | Device selection, live feed, FPS counter, brightness/contrast/exposure, grid overlay, snapshot, MP4 recording |
| **Calibration** | Click-to-map pixel → robot-mm homography calibration workflow |
| **Logs** | Live color-coded console, keyword search, CSV export |
| **History** | Full command table, Undo/Redo, CSV export, clear |
| **Settings** | Theme, language, default port/baud, camera defaults, log preferences — saved to JSON |
| **Error Handling** | Themed dialogs for connection loss, camera failure, serial timeout, uncaught exceptions |

---

## Architecture

The app follows a strict separation between **hardware I/O**, **application state**, and **presentation**:

```
robot/        → Serial I/O, motion command protocol, kinematics, and the
                 RobotController facade that owns live state + history.
camera/       → Threaded OpenCV capture, calibration homography solver,
                 and frame/overlay utilities.
gui/          → CustomTkinter shell (topbar, sidebar, page router) and
                 one module per page, each subscribing to backend state.
gui/widgets/  → Shared themed components: buttons, cards, status pills,
                 dialogs — used everywhere for visual consistency.
utils/        → Cross-cutting concerns: constants/theme tokens, logging,
                 CSV history, JSON config, and animation helpers.
```

Backend managers (`RobotController`, `CameraManager`, `ConfigManager`, `CalibrationManager`, `CsvLogger`) are instantiated once in `gui/main_window.py` and injected into each page. Pages never talk to hardware directly — they subscribe to an observer callback and re-render when state changes, so the GUI thread is never blocked by serial or camera I/O.

---

## Folder Structure

```
dobot_control_center/
├── assets/
│   ├── icons/
│   ├── images/
│   └── themes/
├── config/                  # config.json, camera_calibration.json (generated)
├── logs/                    # application.log, command_log.csv (generated)
├── exports/                 # snapshots, recordings, CSV exports (generated)
├── robot/
│   ├── serial_manager.py    # Threaded PySerial connection manager
│   ├── robot_controller.py  # State, history, observer API — the GUI's entry point
│   ├── movement.py          # High-level motion → wire-protocol command builder
│   └── kinematics.py        # Forward/inverse kinematics (SCARA 2-link model)
├── camera/
│   ├── camera.py            # Threaded OpenCV capture, snapshot, recording
│   ├── calibration.py       # Pixel ↔ robot-mm homography calibration
│   └── vision.py            # Frame conversion, overlays, CTkImage helpers
├── gui/
│   ├── main_window.py       # Root window, manager wiring, page router
│   ├── sidebar.py / topbar.py
│   ├── dashboard.py / robot_page.py / camera_page.py
│   ├── logs_page.py / history_page.py / calibration_page.py
│   ├── settings_page.py / about_page.py
│   └── widgets/
│       ├── buttons.py / cards.py / status.py / dialogs.py
├── utils/
│   ├── constants.py          # Palette, typography, sizing, enums, hardware limits
│   ├── helpers.py            # Pure utility functions
│   ├── logger.py              # Rotating file + GUI live-console logging
│   ├── csv_logger.py         # Durable command history CSV
│   ├── config.py             # JSON-backed app settings
│   └── animations.py          # CTk color/value animation helpers
├── main.py
├── requirements.txt
├── README.md
└── .gitignore
```

---

## Installation

**Requirements:** Python 3.12+

```bash
git clone <your-repo-url> dobot_control_center
cd dobot_control_center
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Running

```bash
python main.py
```

On first launch the app creates `config/`, `logs/`, and `exports/` automatically if they don't already exist, and starts with default settings — no robot or camera connection is required to explore the UI.

---

## Technologies Used

- **Python 3.12+** — core language
- **CustomTkinter** — modern themed desktop UI
- **OpenCV** — live camera capture, overlays, recording
- **PySerial** — robot serial communication
- **Pillow** — image conversion for the UI
- **NumPy** — kinematics and calibration math
- **Threading / Queue** — non-blocking serial and camera I/O
- **Dataclasses / Typing** — structured, type-safe state and config

---

## Future Scope

- Multi-arm fleet management
- Trajectory recording and playback
- Vision-guided pick targeting using the calibration homography
- Cloud telemetry export
- Plugin API for custom end-effector tooling

---

## License

MIT License. See `LICENSE` for full terms.

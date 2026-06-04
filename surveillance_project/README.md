# Real-Time GPU-Based Image Processing for Smart Surveillance Systems

A complete, production-ready surveillance system with YOLOv8 object detection,
DeepSORT multi-object tracking, anomaly detection, and a live web dashboard.

---

## Project Structure

```
surveillance_project/
│
├── main.py                   ← Entry point — run this
├── test_system.py            ← Run this FIRST to verify everything works
├── requirements.txt
├── setup.sh                  ← Linux/Mac one-shot setup
├── setup_windows.bat         ← Windows one-shot setup
│
├── config/
│   └── settings.py           ← ALL configuration lives here
│
├── core/
│   ├── capture.py            ← Thread-safe video capture
│   ├── detector.py           ← YOLOv8 GPU detection
│   ├── tracker.py            ← DeepSORT tracking
│   ├── background_sub.py     ← MOG2 background subtraction
│   ├── anomaly.py            ← Loitering / zone / crowd detection
│   └── pipeline.py           ← Per-camera processing loop
│
├── alerts/
│   └── alert_manager.py      ← Logging, email, WebSocket push
│
├── dashboard/
│   ├── server.py             ← FastAPI routes + MJPEG stream
│   └── html_page.py          ← Self-contained dashboard UI
│
├── utils/
│   ├── fps_counter.py        ← FPS measurement + GPU stats
│   └── recorder.py           ← MP4 recording to disk
│
├── recordings/               ← Auto-created — saved video clips
└── logs/
    └── alerts.log            ← Auto-created — alert history
```

---

## Step-by-Step Setup & Running Guide

### Step 1 — Prerequisites

Make sure you have installed:
- Python 3.10 or newer → https://python.org
- Git (optional) → https://git-scm.com
- NVIDIA GPU drivers (if using GPU) → https://nvidia.com/drivers
- CUDA Toolkit 12.x (recommended) → https://developer.nvidia.com/cuda-downloads

> If you don't have a GPU, the system still works on CPU — just slower (~5–8 FPS instead of 30+).

---

### Step 2 — Get the Project

If you have the files already, `cd` into the project folder:
```bash
cd surveillance_project
```

---

### Step 3 — Run Setup (installs everything automatically)

**Linux / Mac:**
```bash
bash setup.sh
```

**Windows (Command Prompt as Administrator):**
```
setup_windows.bat
```

This will:
1. Create a Python virtual environment (`venv/`)
2. Install PyTorch with CUDA support
3. Install all required libraries
4. Run a system check

---

### Step 4 — Manual Setup (if setup script fails)

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate          # Linux/Mac
venv\Scripts\activate             # Windows

# Install PyTorch (CUDA 12.1 — change cu121 to your CUDA version)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121

# Install all other packages
pip install -r requirements.txt

# Create needed folders
mkdir -p recordings logs
```

---

### Step 5 — Verify Everything Works

```bash
python test_system.py
```

You should see output like:
```
✅ Python 3.11.x
✅ PyTorch 2.2.x  | CUDA: True  | GPU: NVIDIA GeForce RTX 3060
✅ OpenCV 4.9.x
✅ Ultralytics (YOLOv8) available
✅ DeepSORT available
✅ FastAPI 0.111  Uvicorn ...
✅ Camera index 0: readable
✅ YOLOv8n inference test passed  (device=cuda)

8/8 checks passed
✅ All good! Run:  python main.py
```

---

### Step 6 — Configure Your Cameras

Open `config/settings.py` and edit:

```python
# For a single webcam:
CAMERA_SOURCES = {
    "cam_0": 0,          # 0 = default webcam, 1 = second webcam, etc.
}

# For an IP camera (RTSP):
CAMERA_SOURCES = {
    "cam_0": 0,
    "cam_1": "rtsp://admin:password@192.168.1.100:554/stream1",
}

# For a video file (great for testing):
CAMERA_SOURCES = {
    "cam_0": "test_video.mp4",
}
```

Other useful settings:
```python
YOLO_MODEL        = "yolov8n.pt"   # n=nano(fast), s=small, m=medium, l=large
CONFIDENCE_THRESH = 0.50           # detection confidence (0.0 - 1.0)
LOITER_SECONDS    = 10             # seconds before loitering alert
CROWD_THRESHOLD   = 8              # people count before crowd alert
ENABLE_RECORDING  = True           # save annotated video to disk
```

---

### Step 7 — Run the System

```bash
# Make sure venv is active first!
source venv/bin/activate     # Linux/Mac
venv\Scripts\activate        # Windows

# Start the full system with web dashboard
python main.py
```

You will see:
```
=======================================================
  Dashboard → http://localhost:8000
  MJPEG     → http://localhost:8000/stream/cam_0
  API stats → http://localhost:8000/api/stats
  Alerts    → http://localhost:8000/api/alerts
=======================================================
```

Open your browser and go to: **http://localhost:8000**

---

### Other Ways to Run

```bash
# Use a specific webcam
python main.py --cam 1

# Run on a video file
python main.py --source my_video.mp4

# Headless mode (OpenCV window, no browser needed)
python main.py --no-dashboard

# Custom port
python main.py --port 9000

# Change host (to access from other devices on network)
python main.py --host 0.0.0.0 --port 8000
```

---

## What You'll See in the Dashboard

| Feature | Where |
|---|---|
| Live annotated video | Center panel — one feed per camera |
| FPS / people / vehicle counts | Below each video feed |
| Heatmap overlay | Click "Heatmap" button on any camera |
| Background mask | Click "BG Mask" button on any camera |
| Real-time alerts (loitering, zone, crowd) | Right panel — live updates via WebSocket |
| Alert history (JSON) | http://localhost:8000/api/alerts |
| Stats JSON | http://localhost:8000/api/stats |

---

## Adding a Restricted Zone

In `config/settings.py`:
```python
# Define polygon corners as (x, y) pixel coordinates
RESTRICTED_ZONES = [
    [(50, 300), (400, 300), (400, 480), (50, 480)],   # zone 1
    [(600, 0),  (900, 0),  (900, 200), (600, 200)],   # zone 2
]
```

Any object entering a zone triggers a `ZONE_INTRUDE` alert instantly.

---

## Enabling Email Alerts

In `config/settings.py`:
```python
EMAIL_SENDER   = "youremail@gmail.com"
EMAIL_PASSWORD = "your_app_password"     # use Gmail App Password, not main password
EMAIL_RECEIVER = "notify@youremail.com"
```

> For Gmail: enable 2FA, then create an App Password at
> https://myaccount.google.com/apppasswords

---

## Upgrading the Model (More Accuracy)

```python
# In config/settings.py — from fastest to most accurate:
YOLO_MODEL = "yolov8n.pt"   # nano   — 6 MB,  ~30+ FPS on RTX 3060
YOLO_MODEL = "yolov8s.pt"   # small  — 22 MB, ~25 FPS
YOLO_MODEL = "yolov8m.pt"   # medium — 50 MB, ~18 FPS
YOLO_MODEL = "yolov8l.pt"   # large  — 87 MB, ~12 FPS
YOLO_MODEL = "yolov8x.pt"   # xlarge — 131 MB, ~8 FPS
```

The model downloads automatically on first run.

---

## Common Issues & Fixes

| Problem | Fix |
|---|---|
| `No module named 'cv2'` | `pip install opencv-python` |
| `CUDA out of memory` | Switch to `yolov8n.pt` or reduce `FRAME_WIDTH` |
| Camera not opening | Try `--cam 1` or `--cam 2` (different index) |
| Low FPS on CPU | Normal — use `yolov8n.pt`, reduce resolution in `settings.py` |
| RTSP stream drops | Check your camera IP and credentials |
| Port 8000 in use | Run `python main.py --port 8001` |

---

## Hardware Recommendations

| Setup | GPU | Expected FPS |
|---|---|---|
| Budget | GTX 1660 / RTX 2060 | 20–25 FPS |
| Recommended | RTX 3060 / 3070 | 30+ FPS |
| Professional | RTX 4080 / A100 | 60+ FPS, 8+ cameras |
| Edge device | Jetson Orin | 15–20 FPS |
| CPU only | Any | 3–8 FPS |

"""
config/settings.py  -  Central configuration for the surveillance system
"""

# ── Camera / input sources ────────────────────────────────────────────────────
CAMERA_SOURCES = {
    "cam_0": "vtest.avi",
}

# ── Detection model ───────────────────────────────────────────────────────────
YOLO_MODEL        = "yolov8s.pt"
CONFIDENCE_THRESH = 0.40
NMS_IOU_THRESH    = 0.30
DETECT_CLASSES = [0, 2, 3, 5, 7]        # 0 = person only

# ── Tracking ──────────────────────────────────────────────────────────────────
MAX_AGE           = 15
MIN_HITS          = 3
IOU_THRESHOLD     = 0.3

# ── Anomaly / intrusion ───────────────────────────────────────────────────────
LOITER_SECONDS    = 30
CROWD_THRESHOLD   = 15
RESTRICTED_ZONES  = []

# ── GPU / performance ─────────────────────────────────────────────────────────
USE_GPU           = True
TARGET_FPS        = 30
FRAME_WIDTH       = 768
FRAME_HEIGHT      = 576

# ── Recording ─────────────────────────────────────────────────────────────────
ENABLE_RECORDING  = False
RECORDINGS_DIR    = "recordings"
RECORD_FPS        = 20
RECORD_CODEC      = "mp4v"

# ── Alerts ────────────────────────────────────────────────────────────────────
ALERT_LOG_FILE    = "logs/alerts.log"
EMAIL_SENDER      = ""
EMAIL_PASSWORD    = ""
EMAIL_RECEIVER    = ""
SMTP_HOST         = "smtp.gmail.com"
SMTP_PORT         = 587

# ── FastAPI dashboard ─────────────────────────────────────────────────────────
DASHBOARD_HOST    = "0.0.0.0"
DASHBOARD_PORT    = 8000
STREAM_FPS        = 15
"""
main.py  -  Entry point for the Smart Surveillance System

Usage
-----
    python main.py                  # run dashboard + all cameras
    python main.py --no-dashboard   # headless, display windows locally
    python main.py --cam 0          # override camera to index 0
    python main.py --source myvideo.mp4   # run on a video file
"""

import argparse
import signal
import sys
import threading
import time

import uvicorn

from config.settings  import CAMERA_SOURCES, DASHBOARD_HOST, DASHBOARD_PORT
from core.detector    import GPUDetector
from core.pipeline    import SurveillancePipeline
from alerts.alert_manager import AlertManager
from dashboard.server import app, register


def parse_args():
    p = argparse.ArgumentParser(description="GPU-based Smart Surveillance")
    p.add_argument("--no-dashboard", action="store_true",
                   help="Skip web dashboard; show OpenCV windows instead")
    p.add_argument("--cam",    type=int,   default=None,
                   help="Force a single webcam index (e.g. 0)")
    p.add_argument("--source", type=str,   default=None,
                   help="Path to a video file or RTSP URL")
    p.add_argument("--host",   type=str,   default=DASHBOARD_HOST)
    p.add_argument("--port",   type=int,   default=DASHBOARD_PORT)
    return p.parse_args()


def run_local_display(pipelines: dict):
    """
    Fallback when --no-dashboard is set.
    Opens an OpenCV window per camera.
    """
    import cv2
    print("[Main] Press 'q' in any window to quit.")
    while True:
        for cam_id, pipeline in pipelines.items():
            frame = pipeline.get_frame()
            if frame is not None:
                cv2.imshow(cam_id, frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    cv2.destroyAllWindows()


def main():
    args = parse_args()

    # ── build source map ──────────────────────────────────────────────────────
    if args.cam is not None:
        sources = {"cam_0": args.cam}
    elif args.source is not None:
        sources = {"cam_0": args.source}
    else:
        sources = CAMERA_SOURCES

    print(f"[Main] Camera sources: {sources}")

    # ── create shared objects ─────────────────────────────────────────────────
    print("[Main] Loading detector …")
    detector  = GPUDetector()
    alert_mgr = AlertManager()

    # ── start pipelines ───────────────────────────────────────────────────────
    pipelines: dict[str, SurveillancePipeline] = {}
    for cam_id, source in sources.items():
        p = SurveillancePipeline(cam_id, source, detector, alert_mgr)
        p.start()
        pipelines[cam_id] = p

    # ── graceful shutdown handler ─────────────────────────────────────────────
    def shutdown(sig, frame):
        print("\n[Main] Shutting down …")
        for p in pipelines.values():
            p.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT,  shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    # ── launch ────────────────────────────────────────────────────────────────
    if args.no_dashboard:
        run_local_display(pipelines)
    else:
        # inject pipelines into FastAPI
        register(pipelines, alert_mgr)

        print(f"\n{'='*55}")
        print(f"  Dashboard → http://localhost:{args.port}")
        print(f"  MJPEG     → http://localhost:{args.port}/stream/cam_0")
        print(f"  API stats → http://localhost:{args.port}/api/stats")
        print(f"  Alerts    → http://localhost:{args.port}/api/alerts")
        print(f"{'='*55}\n")

        uvicorn.run(
            app,
            host=args.host,
            port=args.port,
            log_level="warning",   # keep terminal clean
        )


if __name__ == "__main__":
    main()

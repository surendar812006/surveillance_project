"""
core/capture.py  -  Thread-safe video capture with hardware decode support
"""

import cv2
import threading
import time
import numpy as np
from config.settings import FRAME_WIDTH, FRAME_HEIGHT, TARGET_FPS


class VideoCapture:
    """
    Wraps cv2.VideoCapture in a background thread so the main processing
    loop is never blocked waiting for a frame to arrive from the camera.

    Usage
    -----
        cap = VideoCapture(0)           # webcam
        cap = VideoCapture("rtsp://…")  # IP camera
        cap = VideoCapture("clip.mp4")  # video file

        cap.start()
        frame, ok = cap.read()
        cap.stop()
    """

    def __init__(self, source):
        self.source = source
        self._cap: cv2.VideoCapture | None = None
        self._frame: np.ndarray | None = None
        self._ok: bool = False
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self.fps_actual: float = 0.0

    # ── lifecycle ─────────────────────────────────────────────────────────────

    def start(self):
        self._cap = self._open()
        self._thread = threading.Thread(target=self._reader, daemon=True)
        self._thread.start()
        # wait up to 3 s for the first frame
        for _ in range(30):
            if self._ok:
                break
            time.sleep(0.1)
        return self

    def stop(self):
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=2)
        if self._cap:
            self._cap.release()
        print(f"[Capture:{self.source}] Stopped.")

    # ── frame access ──────────────────────────────────────────────────────────

    def read(self) -> tuple[np.ndarray | None, bool]:
        with self._lock:
            return (self._frame.copy() if self._frame is not None else None,
                    self._ok)

    @property
    def is_opened(self) -> bool:
        return self._cap is not None and self._cap.isOpened()

    # ── internals ─────────────────────────────────────────────────────────────

    def _open(self) -> cv2.VideoCapture:
        src = self.source
        if isinstance(src, str) and src.startswith("rtsp"):
            # GStreamer / FFMPEG backend — lower latency for RTSP
            cap = cv2.VideoCapture(src, cv2.CAP_FFMPEG)
        else:
            cap = cv2.VideoCapture(src)

        if not cap.isOpened():
            raise RuntimeError(f"Cannot open source: {src}")

        cap.set(cv2.CAP_PROP_FRAME_WIDTH,  FRAME_WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
        cap.set(cv2.CAP_PROP_FPS,          TARGET_FPS)
        cap.set(cv2.CAP_PROP_BUFFERSIZE,   1) 
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG')) # keep buffer tiny → fresh frames

        actual_fps = cap.get(cv2.CAP_PROP_FPS) or TARGET_FPS
        print(f"[Capture:{src}] Opened at "
              f"{int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))}×"
              f"{int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))} "
              f"@ {actual_fps:.1f} fps")
        return cap

    def _reader(self):
        """Background thread — continuously grabs the latest frame."""
        prev = time.time()
        while not self._stop_event.is_set():
            ret, frame = self._cap.read()
            if not ret:
                # end of file or camera disconnect — try to reopen once
                print(f"[Capture:{self.source}] Stream ended / lost. Retrying …")
                time.sleep(1)
                self._cap.release()
                try:
                    self._cap = self._open()
                except RuntimeError:
                    self._ok = False
                    break
                continue

            now = time.time()
            self.fps_actual = 1.0 / max(now - prev, 1e-6)
            prev = now

            with self._lock:
                self._frame = frame
                self._ok = True

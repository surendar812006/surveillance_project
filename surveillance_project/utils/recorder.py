"""
utils/recorder.py  -  Annotated video recording to disk
"""

import cv2
import os
import time
from config.settings import RECORDINGS_DIR, RECORD_FPS, RECORD_CODEC


class VideoRecorder:
    """
    Writes annotated frames to an MP4 file.
    A new file is started each time start() is called.
    """

    def __init__(self, cam_id: str = "cam"):
        self.cam_id = cam_id
        self._writer: cv2.VideoWriter | None = None
        self._path: str = ""
        os.makedirs(RECORDINGS_DIR, exist_ok=True)

    def start(self, width: int, height: int):
        ts = time.strftime("%Y%m%d_%H%M%S")
        self._path = os.path.join(RECORDINGS_DIR, f"{self.cam_id}_{ts}.mp4")
        fourcc = cv2.VideoWriter_fourcc(*RECORD_CODEC)
        self._writer = cv2.VideoWriter(
            self._path, fourcc, RECORD_FPS, (width, height)
        )
        print(f"[Recorder] Recording to: {self._path}")

    def write(self, frame):
        if self._writer and self._writer.isOpened():
            self._writer.write(frame)

    def stop(self):
        if self._writer:
            self._writer.release()
            self._writer = None
        print(f"[Recorder] Saved: {self._path}")

    @property
    def is_recording(self) -> bool:
        return self._writer is not None and self._writer.isOpened()

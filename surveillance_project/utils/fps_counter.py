"""
utils/fps_counter.py  -  Rolling FPS & GPU stats overlay
"""

import time
import collections
import cv2
import numpy as np


class FPSCounter:
    """Smooth FPS estimate using a rolling window of frame timestamps."""

    def __init__(self, window: int = 30):
        self._times: collections.deque = collections.deque(maxlen=window)

    def tick(self):
        self._times.append(time.perf_counter())

    @property
    def fps(self) -> float:
        if len(self._times) < 2:
            return 0.0
        return (len(self._times) - 1) / (self._times[-1] - self._times[0] + 1e-9)

    def annotate(self, frame: np.ndarray,
                 extra_lines: list[str] | None = None) -> np.ndarray:
        """Draw FPS + optional extra info in the top-left corner."""
        lines = [f"FPS: {self.fps:.1f}"] + (extra_lines or [])
        x, y0 = 10, 28
        for i, line in enumerate(lines):
            y = y0 + i * 22
            cv2.putText(frame, line, (x, y),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 0, 0),   3)
            cv2.putText(frame, line, (x, y),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 180), 1)
        return frame


def gpu_info() -> str:
    """Return a short GPU memory string (requires torch)."""
    try:
        import torch
        if torch.cuda.is_available():
            allocated = torch.cuda.memory_allocated(0) / 1e6
            reserved  = torch.cuda.memory_reserved(0) / 1e6
            return f"GPU {allocated:.0f}/{reserved:.0f}MB"
    except Exception:
        pass
    return "GPU: n/a"

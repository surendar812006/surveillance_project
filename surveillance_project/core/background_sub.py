"""
core/background_sub.py  -  GPU-accelerated background subtraction (MOG2)
Falls back to CPU MOG2 if CUDA OpenCV is not available.
"""

import cv2
import numpy as np


class BackgroundSubtractor:
    """
    Motion detection via background subtraction.
    Uses cv2.cuda.createBackgroundSubtractorMOG2 when available,
    otherwise falls back to the standard CPU version.
    """

    def __init__(self):
        self._gpu = False
        try:
            self._mog2 = cv2.cuda.createBackgroundSubtractorMOG2(
                history=500, varThreshold=50, detectShadows=False
            )
            self._gpu = True
            print("[BGSub] Using CUDA-accelerated MOG2.")
        except AttributeError:
            self._mog2 = cv2.createBackgroundSubtractorMOG2(
                history=500, varThreshold=50, detectShadows=False
            )
            print("[BGSub] Using CPU MOG2 (CUDA not available).")

    def apply(self, frame: np.ndarray) -> np.ndarray:
        """
        Returns a binary foreground mask (uint8, same H×W as frame).
        White pixels = moving foreground.
        """
        if self._gpu:
            gpu_frame = cv2.cuda_GpuMat()
            gpu_frame.upload(frame)
            gpu_gray = cv2.cuda.cvtColor(gpu_frame, cv2.COLOR_BGR2GRAY)
            gpu_mask = self._mog2.apply(gpu_gray, learningRate=-1)
            mask = gpu_mask.download()
        else:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            mask = self._mog2.apply(gray, learningRate=-1)

        # morphological cleanup
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_DILATE, kernel)
        return mask

    def motion_regions(self, mask: np.ndarray, min_area: int = 1500) -> list:
        """
        Returns list of bounding boxes [(x,y,w,h), ...] for
        connected motion blobs larger than min_area pixels.
        """
        contours, _ = cv2.findContours(
            mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        regions = []
        for c in contours:
            if cv2.contourArea(c) >= min_area:
                regions.append(cv2.boundingRect(c))
        return regions

    def annotate(self, frame: np.ndarray, regions: list) -> np.ndarray:
        """Draw cyan motion boxes onto a copy of the frame."""
        out = frame.copy()
        for (x, y, w, h) in regions:
            cv2.rectangle(out, (x, y), (x + w, y + h), (255, 230, 0), 1)
        return out

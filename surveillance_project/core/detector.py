"""
core/detector.py  -  YOLOv8 object detection with GPU acceleration
"""

import torch
import numpy as np
from ultralytics import YOLO
from config.settings import (
    YOLO_MODEL, CONFIDENCE_THRESH, NMS_IOU_THRESH,
    DETECT_CLASSES, USE_GPU
)


class GPUDetector:
    """Wraps YOLOv8 inference on GPU (falls back to CPU gracefully)."""

    COCO_NAMES = {
        0: "person", 1: "bicycle", 2: "car", 3: "motorcycle",
        5: "bus", 7: "truck", 14: "bird", 15: "cat", 16: "dog",
    }

    def __init__(self):
        self.device = self._pick_device()
        print(f"[Detector] Loading {YOLO_MODEL} on {self.device} ...")
        self.model = YOLO(YOLO_MODEL)
        self.model.to(self.device)
        # warm-up pass so first real frame isn't slow
        dummy = torch.zeros(1, 3, 640, 640).to(self.device)
        self.model(dummy, verbose=False)
        print("[Detector] Ready.")

    # ── internal helpers ──────────────────────────────────────────────────────

    @staticmethod
    def _pick_device():
        if USE_GPU and torch.cuda.is_available():
            name = torch.cuda.get_device_name(0)
            print(f"[Detector] GPU detected: {name}")
            return "cuda"
        print("[Detector] No GPU found — using CPU (slower).")
        return "cpu"

    # ── public API ────────────────────────────────────────────────────────────

    def detect(self, frame: np.ndarray) -> list[dict]:
        """
        Run inference on a single BGR frame.

        Returns a list of dicts:
          { "bbox": [x1,y1,x2,y2], "confidence": float,
            "class_id": int,       "class_name": str }
        """
        results = self.model(
            frame,
            conf=CONFIDENCE_THRESH,
            iou=NMS_IOU_THRESH,
            classes=DETECT_CLASSES,
            verbose=False,
            device=self.device,
        )[0]

        detections = []
        for box in results.boxes:
            cls_id = int(box.cls[0])
            detections.append({
                "bbox":       [int(v) for v in box.xyxy[0].tolist()],
                "confidence": float(box.conf[0]),
                "class_id":   cls_id,
                "class_name": self.COCO_NAMES.get(cls_id, f"cls_{cls_id}"),
            })
        return detections

    def annotate(self, frame: np.ndarray, detections: list[dict]) -> np.ndarray:
        """Draw bounding boxes and labels onto a copy of the frame."""
        import cv2
        out = frame.copy()
        COLORS = {
            "person":     (0, 255, 100),
            "car":        (0, 180, 255),
            "motorcycle": (255, 140,   0),
            "bus":        (255,   0, 200),
            "truck":      (200, 200,   0),
        }
        for d in detections:
            x1, y1, x2, y2 = d["bbox"]
            color = COLORS.get(d["class_name"], (180, 180, 180))
            cv2.rectangle(out, (x1, y1), (x2, y2), color, 2)
            label = f"{d['class_name']} {d['confidence']:.2f}"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1)
            cv2.rectangle(out, (x1, y1 - th - 8), (x1 + tw + 4, y1), color, -1)
            cv2.putText(out, label, (x1 + 2, y1 - 4),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 1)
        return out

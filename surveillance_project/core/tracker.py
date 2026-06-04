"""
core/tracker.py  -  DeepSORT multi-object tracking
"""

import numpy as np
from deep_sort_realtime.deepsort_tracker import DeepSort
from config.settings import MAX_AGE, MIN_HITS


class ObjectTracker:
    """Wraps DeepSORT to maintain persistent track IDs across frames."""

    def __init__(self):
        self.tracker = DeepSort(
            max_age=MAX_AGE,
            n_init=MIN_HITS,
            nn_budget=100,
            embedder="mobilenet",       # lightweight Re-ID embedder
            half=True,                  # FP16 for speed
            embedder_gpu=True,          # use GPU for appearance features
        )
        print("[Tracker] DeepSORT initialised.")

    def update(self, detections: list[dict], frame: np.ndarray) -> list[dict]:
        """
        Feed new detections + raw frame into the tracker.

        Returns a list of active tracks:
          { "track_id": int, "bbox": [x1,y1,x2,y2],
            "class_name": str, "confidence": float }
        """
        # DeepSORT input format: [([x1,y1,w,h], confidence, class_name), ...]
        ds_input = []
        for d in detections:
            x1, y1, x2, y2 = d["bbox"]
            w, h = x2 - x1, y2 - y1
            ds_input.append(([x1, y1, w, h], d["confidence"], d["class_name"]))

        raw_tracks = self.tracker.update_tracks(ds_input, frame=frame)

        tracks = []
        for t in raw_tracks:
            if not t.is_confirmed():
                continue
            ltrb = t.to_ltrb()
            tracks.append({
                "track_id":   t.track_id,
                "bbox":       [int(v) for v in ltrb],
                "class_name": t.get_det_class() or "unknown",
                "confidence": t.get_det_conf() or 0.0,
            })
        return tracks

    def annotate(self, frame: np.ndarray, tracks: list[dict]) -> np.ndarray:
        """Draw track IDs and bounding boxes onto a copy of the frame."""
        import cv2
        out = frame.copy()
        for t in tracks:
            x1, y1, x2, y2 = t["bbox"]
            tid = t["track_id"]
            cv2.rectangle(out, (x1, y1), (x2, y2), (50, 220, 255), 2)
            label = f"ID:{tid} {t['class_name']}"
            cv2.putText(out, label, (x1, y1 - 6),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (50, 220, 255), 2)
        return out

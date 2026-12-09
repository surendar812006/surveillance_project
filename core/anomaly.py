"""
core/anomaly.py  -  Loitering, crowd density, zone-intrusion detection
"""

import time
import numpy as np
import cv2
from config.settings import LOITER_SECONDS, CROWD_THRESHOLD, RESTRICTED_ZONES


class AnomalyDetector:
    """
    Analyses per-frame track data and fires anomaly events.

    Supported anomalies
    -------------------
    - LOITERING   : person/object stays in one area for too long
    - CROWD_DENSE : number of people exceeds threshold
    - ZONE_INTRUDE: object enters a restricted polygon zone
    """

    def __init__(self):
        # {track_id: {"first_seen": timestamp, "bbox": [...], "alerted": bool}}
        self._track_history: dict = {}
        print("[Anomaly] Detector ready.")

    # ── public API ────────────────────────────────────────────────────────────

    def update(self, tracks: list[dict], frame: np.ndarray) -> list[dict]:
        """
        Call once per frame with the current list of confirmed tracks.

        Returns a list of anomaly events (may be empty):
          { "type": str, "track_id": int|None, "message": str,
            "bbox": list|None, "zone_idx": int|None }
        """
        now = time.time()
        events = []

        # ── prune disappeared tracks ──────────────────────────────────────────
        active_ids = {t["track_id"] for t in tracks}
        for tid in list(self._track_history.keys()):
            if tid not in active_ids:
                del self._track_history[tid]

        # ── per-track checks ──────────────────────────────────────────────────
        person_count = 0
        for t in tracks:
            tid = t["track_id"]
            cls = t["class_name"]
            bbox = t["bbox"]

            if tid not in self._track_history:
                self._track_history[tid] = {
                    "first_seen": now, "bbox": bbox, "alerted": False
                }
            else:
                self._track_history[tid]["bbox"] = bbox

            if cls == "person":
                person_count += 1

            # loitering check
            elapsed = now - self._track_history[tid]["first_seen"]
            if elapsed > LOITER_SECONDS and not self._track_history[tid]["alerted"]:
                self._track_history[tid]["alerted"] = True
                events.append({
                    "type":    "LOITERING",
                    "track_id": tid,
                    "message": f"ID {tid} ({cls}) loitering for {elapsed:.0f}s",
                    "bbox":    bbox,
                    "zone_idx": None,
                })

            # zone-intrusion check
            cx = (bbox[0] + bbox[2]) // 2
            cy = (bbox[1] + bbox[3]) // 2
            for zi, zone in enumerate(RESTRICTED_ZONES):
                if self._point_in_polygon(cx, cy, zone):
                    events.append({
                        "type":    "ZONE_INTRUDE",
                        "track_id": tid,
                        "message": f"ID {tid} ({cls}) entered zone {zi}",
                        "bbox":    bbox,
                        "zone_idx": zi,
                    })

        # ── crowd-density check ───────────────────────────────────────────────
        if person_count >= CROWD_THRESHOLD:
            events.append({
                "type":    "CROWD_DENSE",
                "track_id": None,
                "message": f"Crowd density alert: {person_count} people detected",
                "bbox":    None,
                "zone_idx": None,
            })

        return events

    def draw_zones(self, frame: np.ndarray) -> np.ndarray:
        """Overlay restricted zones as semi-transparent red polygons."""
        overlay = frame.copy()
        for zone in RESTRICTED_ZONES:
            pts = np.array(zone, dtype=np.int32)
            cv2.fillPoly(overlay, [pts], (0, 0, 200))
            cv2.polylines(frame, [pts], True, (0, 0, 255), 2)
        return cv2.addWeighted(overlay, 0.25, frame, 0.75, 0)

def draw_heatmap(self, frame: np.ndarray, tracks: list[dict]) -> np.ndarray:
    """Generate a simple centroid-based density heatmap overlay."""
    h, w = frame.shape[:2]
    heat = np.zeros((h, w), dtype=np.float32)
    for t in tracks:
        x1, y1, x2, y2 = t["bbox"]
        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
        cx = max(0, min(cx, w - 1))
        cy = max(0, min(cy, h - 1))
        heat[cy, cx] += 1.0
    # Gaussian blur to spread the heat
    heat = cv2.GaussianBlur(heat, (0, 0), sigmaX=40, sigmaY=40)
    # Fix: ensure correct type for applyColorMap
    if heat.max() > 0:
        heat = (heat / heat.max() * 255)
    heat = np.clip(heat, 0, 255).astype(np.uint8)
    heat = np.ascontiguousarray(heat)
    colored = cv2.applyColorMap(heat, cv2.COLORMAP_JET)
    # resize colored if shape mismatch
    if colored.shape[:2] != frame.shape[:2]:
        colored = cv2.resize(colored, (w, h))
    return cv2.addWeighted(frame, 0.65, colored, 0.35, 0)

    # ── helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _point_in_polygon(x: int, y: int, polygon: list) -> bool:
        """Ray-casting algorithm — O(n) per check."""
        n = len(polygon)
        inside = False
        px, py = x, y
        j = n - 1
        for i in range(n):
            xi, yi = polygon[i]
            xj, yj = polygon[j]
            if ((yi > py) != (yj > py)) and (
                px < (xj - xi) * (py - yi) / (yj - yi + 1e-9) + xi
            ):
                inside = not inside
            j = i
        return inside

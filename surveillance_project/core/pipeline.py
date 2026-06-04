"""
core/pipeline.py  -  Main per-camera processing pipeline
"""

import threading
import time
import cv2
import numpy as np

from core.capture         import VideoCapture
from core.detector        import GPUDetector
from core.tracker         import ObjectTracker
from core.anomaly         import AnomalyDetector
from core.background_sub  import BackgroundSubtractor
from utils.fps_counter    import FPSCounter, gpu_info
from utils.recorder       import VideoRecorder
from alerts.alert_manager import AlertManager
from config.settings      import ENABLE_RECORDING, FRAME_WIDTH, FRAME_HEIGHT


class SurveillancePipeline:

    STATIC_SKIP_THRESHOLD = 5

    def __init__(self, cam_id, source, detector, alert_mgr):
        self.cam_id    = cam_id
        self.source    = source
        self.detector  = detector
        self.alert_mgr = alert_mgr

        self.tracker   = ObjectTracker()
        self.anomaly   = AnomalyDetector()
        self.bg_sub    = BackgroundSubtractor()
        self.fps_ctr   = FPSCounter()
        self.recorder  = VideoRecorder(cam_id)

        self._latest_frame  = None
        self._frame_lock    = threading.Lock()
        self._stop_event    = threading.Event()
        self._show_heatmap  = False
        self._show_bg_mask  = False
        self._heat_accum    = None

        self.stats = {
            "cam_id": cam_id, "fps": 0.0, "people": 0,
            "vehicles": 0, "total_objects": 0,
            "alerts_today": 0, "gpu": "n/a", "status": "starting",
        }
        self._thread = None

    # ── public controls ───────────────────────────────────────────────────────

    def start(self):
        self._thread = threading.Thread(
            target=self._run, daemon=True, name=f"pipeline-{self.cam_id}"
        )
        self._thread.start()
        print(f"[Pipeline:{self.cam_id}] Started.")
        return self

    def stop(self):
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=5)
        if self.recorder.is_recording:
            self.recorder.stop()

    def get_frame(self):
        with self._frame_lock:
            return self._latest_frame.copy() if self._latest_frame is not None else None

    def toggle_heatmap(self):
        self._show_heatmap = not self._show_heatmap
        if self._show_heatmap:
            self._show_bg_mask = False
        print(f"[Pipeline:{self.cam_id}] Heatmap: {self._show_heatmap}")

    def toggle_bg_mask(self):
        self._show_bg_mask = not self._show_bg_mask
        if self._show_bg_mask:
            self._show_heatmap = False
        print(f"[Pipeline:{self.cam_id}] BG Mask: {self._show_bg_mask}")

    # ── main loop ─────────────────────────────────────────────────────────────

    def _run(self):
        cap = VideoCapture(self.source).start()
        if not cap.is_opened:
            self.stats["status"] = "error"
            return

        if ENABLE_RECORDING:
            self.recorder.start(FRAME_WIDTH, FRAME_HEIGHT)

        static_count = 0
        last_tracks  = []
        alerts_today = 0
        self.stats["status"] = "running"

        while not self._stop_event.is_set():
            frame, ok = cap.read()
            if not ok or frame is None:
                time.sleep(0.01)
                continue

            self.fps_ctr.tick()
            h, w = frame.shape[:2]

            # initialise heatmap accumulator
            if self._heat_accum is None or self._heat_accum.shape != (h, w):
                self._heat_accum = np.zeros((h, w), dtype=np.float32)

            # ── background subtraction ────────────────────────────────────────
            mask    = self.bg_sub.apply(frame)
            regions = self.bg_sub.motion_regions(mask)

            if len(regions) == 0:
                static_count += 1
            else:
                static_count = 0

            if static_count > self.STATIC_SKIP_THRESHOLD:
                self._publish(self._build_output(frame, mask, last_tracks, h, w),
                              last_tracks)
                continue

            # ── detection ─────────────────────────────────────────────────────
            detections = self.detector.detect(frame)

            # ── tracking ──────────────────────────────────────────────────────
            tracks = self.tracker.update(detections, frame)
            last_tracks = tracks

            # ── update heatmap ────────────────────────────────────────────────
            for t in tracks:
                x1, y1, x2, y2 = t["bbox"]
                cx = max(0, min((x1 + x2) // 2, w - 1))
                cy = max(0, min((y1 + y2) // 2, h - 1))
                self._heat_accum[cy, cx] += 1.0

            # ── anomaly detection ─────────────────────────────────────────────
            events = self.anomaly.update(tracks, frame)
            self.alert_mgr.process(events)
            alerts_today += len(events)

            # ── build output frame ────────────────────────────────────────────
            annotated = self._build_output(frame, mask, tracks, h, w)

            # stats overlay
            people   = sum(1 for t in tracks if t["class_name"] == "person")
            vehicles = sum(1 for t in tracks if t["class_name"] in
                           ("car", "motorcycle", "bus", "truck"))

            self.fps_ctr.annotate(annotated, [
                f"Objects: {len(tracks)}  People: {people}",
                f"Alerts:  {alerts_today}",
                gpu_info(),
            ])
            cv2.putText(annotated, f"CAM: {self.cam_id}",
                        (w - 160, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 3)
            cv2.putText(annotated, f"CAM: {self.cam_id}",
                        (w - 160, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)

            if ENABLE_RECORDING and self.recorder.is_recording:
                self.recorder.write(annotated)

            self._publish(annotated, tracks, people, vehicles, alerts_today)

        cap.stop()

    # ── frame builder ─────────────────────────────────────────────────────────

    def _build_output(self, frame, mask, tracks, h, w):
        try:
            if self._show_bg_mask:
                base = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
                regions = self.bg_sub.motion_regions(mask)
                for (x, y, bw, bh) in regions:
                    cv2.rectangle(base, (x, y), (x + bw, y + bh), (0, 255, 255), 2)
                return base

            base = frame.copy()
            base = self.anomaly.draw_zones(base)
            regions = self.bg_sub.motion_regions(mask)
           # base = self.bg_sub.annotate(base, regions)
            base = self.tracker.annotate(base, tracks)

            if self._show_heatmap and self._heat_accum is not None:
                heat = self._heat_accum.copy()
                if heat.max() > 0:
                    heat = (heat / heat.max() * 255)
                heat = np.clip(heat, 0, 255).astype(np.uint8)
                heat = np.ascontiguousarray(heat)
                colored = cv2.applyColorMap(heat, cv2.COLORMAP_JET)
                if colored.shape[:2] != (h, w):
                    colored = cv2.resize(colored, (w, h))
                base = cv2.addWeighted(base, 0.55, colored, 0.45, 0)

            return base

        except Exception as e:
            print(f"[Pipeline:{self.cam_id}] Frame build error: {e}")
            return frame.copy()

    # ── publish ───────────────────────────────────────────────────────────────

    def _publish(self, frame, tracks, people=0, vehicles=0, alerts=0):
        with self._frame_lock:
            self._latest_frame = frame
        actual_people   = sum(1 for t in tracks if t["class_name"] == "person")
        actual_vehicles = sum(1 for t in tracks if t["class_name"] in
                             ("car", "motorcycle", "bus", "truck"))
        self.stats.update({
            "fps":           round(self.fps_ctr.fps, 1),
            "people":        actual_people,
            "vehicles":      actual_vehicles,
            "total_objects": len(tracks),
            "alerts_today":  alerts,
            "gpu":           gpu_info(),
        })
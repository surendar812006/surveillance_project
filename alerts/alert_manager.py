"""
alerts/alert_manager.py  -  Alert logging, email notification, event queue
"""

import os
import time
import json
import smtplib
import logging
import threading
import queue
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from config.settings import (
    ALERT_LOG_FILE,
    EMAIL_SENDER, EMAIL_PASSWORD, EMAIL_RECEIVER,
    SMTP_HOST, SMTP_PORT,
)


class AlertManager:
    """
    Receives anomaly events, logs them to file, pushes them to a WebSocket
    broadcast queue, and optionally sends email notifications.

    Thread-safe: can be called from the processing thread while the
    FastAPI background thread drains the broadcast queue.
    """

    def __init__(self):
        self._setup_logger()
        self._event_queue: queue.Queue = queue.Queue(maxsize=500)
        self._email_enabled = bool(EMAIL_SENDER and EMAIL_RECEIVER)
        # cooldown: track_id → last alert time, to avoid spam
        self._cooldown: dict[str, float] = {}
        self._cooldown_lock = threading.Lock()
        self.COOLDOWN_SECS = 15
        print(f"[Alerts] Initialised. Email: {'ON' if self._email_enabled else 'OFF'}")

    # ── public API ────────────────────────────────────────────────────────────

    def process(self, events: list[dict]):
        """
        Call with the list returned by AnomalyDetector.update() each frame.
        Deduplicates via cooldown, logs, queues for WebSocket, optionally emails.
        """
        for evt in events:
            key = f"{evt['type']}_{evt.get('track_id', 'global')}"
            if self._is_cooling_down(key):
                continue
            self._reset_cooldown(key)
            self._log(evt)
            self._enqueue(evt)
            if self._email_enabled and evt["type"] in ("ZONE_INTRUDE", "LOITERING"):
                threading.Thread(
                    target=self._send_email,
                    args=(evt,),
                    daemon=True,
                ).start()

    def get_recent(self, n: int = 50) -> list[dict]:
        """Return up to n most recent alert dicts from the log file."""
        if not os.path.exists(ALERT_LOG_FILE):
            return []
        with open(ALERT_LOG_FILE) as f:
            lines = f.readlines()
        results = []
        for line in reversed(lines[-n:]):
            try:
                results.append(json.loads(line.strip()))
            except json.JSONDecodeError:
                continue
        return list(reversed(results))

    def drain_queue(self) -> list[dict]:
        """Non-blocking drain — used by the WebSocket broadcaster."""
        items = []
        while not self._event_queue.empty():
            try:
                items.append(self._event_queue.get_nowait())
            except queue.Empty:
                break
        return items

    # ── internals ─────────────────────────────────────────────────────────────

    def _setup_logger(self):
        os.makedirs(os.path.dirname(ALERT_LOG_FILE), exist_ok=True)
        self._logger = logging.getLogger("alerts")
        self._logger.setLevel(logging.INFO)
        if not self._logger.handlers:
            fh = logging.FileHandler(ALERT_LOG_FILE)
            fh.setFormatter(logging.Formatter("%(message)s"))
            self._logger.addHandler(fh)
            ch = logging.StreamHandler()
            ch.setFormatter(logging.Formatter("[ALERT] %(message)s"))
            self._logger.addHandler(ch)

    def _log(self, evt: dict):
        record = {
            "time":    time.strftime("%Y-%m-%d %H:%M:%S"),
            "type":    evt["type"],
            "message": evt["message"],
        }
        self._logger.info(json.dumps(record))

    def _enqueue(self, evt: dict):
        record = {
            "time":    time.strftime("%H:%M:%S"),
            "type":    evt["type"],
            "message": evt["message"],
        }
        try:
            self._event_queue.put_nowait(record)
        except queue.Full:
            self._event_queue.get_nowait()   # drop oldest
            self._event_queue.put_nowait(record)

    def _is_cooling_down(self, key: str) -> bool:
        with self._cooldown_lock:
            last = self._cooldown.get(key, 0)
            return (time.time() - last) < self.COOLDOWN_SECS

    def _reset_cooldown(self, key: str):
        with self._cooldown_lock:
            self._cooldown[key] = time.time()

    def _send_email(self, evt: dict):
        try:
            msg = MIMEMultipart()
            msg["From"]    = EMAIL_SENDER
            msg["To"]      = EMAIL_RECEIVER
            msg["Subject"] = f"[Surveillance Alert] {evt['type']}"
            body = (
                f"Alert type : {evt['type']}\n"
                f"Time       : {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"Message    : {evt['message']}\n"
            )
            msg.attach(MIMEText(body, "plain"))
            with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
                server.starttls()
                server.login(EMAIL_SENDER, EMAIL_PASSWORD)
                server.sendmail(EMAIL_SENDER, EMAIL_RECEIVER, msg.as_string())
        except Exception as exc:
            print(f"[Alerts] Email send failed: {exc}")

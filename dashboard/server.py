"""
dashboard/server.py  -  FastAPI web server

Endpoints
---------
GET  /                   → live dashboard HTML page
GET  /stream/{cam_id}    → MJPEG video stream
GET  /api/stats          → JSON stats for all cameras
GET  /api/alerts         → JSON list of recent alerts
WS   /ws/alerts          → WebSocket real-time alert push
POST /api/toggle/heatmap/{cam_id}
POST /api/toggle/bgmask/{cam_id}
"""

import asyncio
import json
import time
from typing import AsyncGenerator

import cv2
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse

from dashboard.html_page import DASHBOARD_HTML


app = FastAPI(title="Smart Surveillance Dashboard")

# These are injected by main.py after pipelines are created
_pipelines: dict   = {}
_alert_mgr         = None


def register(pipelines: dict, alert_mgr):
    """Called by main.py to inject runtime objects."""
    global _pipelines, _alert_mgr
    _pipelines = pipelines
    _alert_mgr = alert_mgr


# ── HTML dashboard ────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def root():
    cam_ids = list(_pipelines.keys())
    html = DASHBOARD_HTML.replace("__CAM_IDS__", json.dumps(cam_ids))
    return HTMLResponse(content=html)


# ── MJPEG stream ──────────────────────────────────────────────────────────────

async def _mjpeg_generator(cam_id: str) -> AsyncGenerator[bytes, None]:
    pipeline = _pipelines.get(cam_id)
    if pipeline is None:
        return

    delay = 1.0 / 15   # 15 fps stream to browser
    while True:
        frame = pipeline.get_frame()
        if frame is None:
            await asyncio.sleep(delay)
            continue
        ret, buf = cv2.imencode(
            ".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80]
        )
        if not ret:
            await asyncio.sleep(delay)
            continue
        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n"
            + buf.tobytes()
            + b"\r\n"
        )
        await asyncio.sleep(delay)


@app.get("/stream/{cam_id}")
async def stream(cam_id: str):
    return StreamingResponse(
        _mjpeg_generator(cam_id),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


# ── REST API ──────────────────────────────────────────────────────────────────

@app.get("/api/stats")
async def get_stats():
    return JSONResponse({
        cam_id: p.stats for cam_id, p in _pipelines.items()
    })


@app.get("/api/alerts")
async def get_alerts():
    if _alert_mgr is None:
        return JSONResponse([])
    return JSONResponse(_alert_mgr.get_recent(100))


@app.post("/api/toggle/heatmap/{cam_id}")
async def toggle_heatmap(cam_id: str):
    p = _pipelines.get(cam_id)
    if p:
        p.toggle_heatmap()
    return {"ok": True}


@app.post("/api/toggle/bgmask/{cam_id}")
async def toggle_bgmask(cam_id: str):
    p = _pipelines.get(cam_id)
    if p:
        p.toggle_bg_mask()
    return {"ok": True}


# ── WebSocket alerts push ─────────────────────────────────────────────────────

_ws_clients: list[WebSocket] = []


@app.websocket("/ws/alerts")
async def ws_alerts(websocket: WebSocket):
    await websocket.accept()
    _ws_clients.append(websocket)
    try:
        while True:
            await asyncio.sleep(1)
            if _alert_mgr is None:
                continue
            events = _alert_mgr.drain_queue()
            for evt in events:
                for client in list(_ws_clients):
                    try:
                        await client.send_text(json.dumps(evt))
                    except Exception:
                        pass
    except WebSocketDisconnect:
        pass
    finally:
        if websocket in _ws_clients:
            _ws_clients.remove(websocket)

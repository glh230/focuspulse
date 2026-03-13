"""
FocusPulse — WebSocket Router
WS /ws/focus — Real-time focus score stream
"""
import asyncio
import json
import logging
from datetime import datetime

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()
logger = logging.getLogger(__name__)


@router.websocket("/ws/focus")
async def focus_websocket(websocket: WebSocket):
    """
    Streams live focus score updates to connected clients.
    Sends a JSON message every 5 seconds:
    {
        "score": 0.87,
        "state": "flow",
        "timestamp": "2026-03-13T17:30:00"
    }
    """
    await websocket.accept()
    logger.info(f"WebSocket client connected: {websocket.client}")

    try:
        collector = websocket.app.state.activity_collector
        while True:
            payload = {
                "score": collector.current_score,
                "state": collector.current_state,
                "timestamp": datetime.utcnow().isoformat(),
            }
            await websocket.send_text(json.dumps(payload))
            await asyncio.sleep(5)
    except WebSocketDisconnect:
        logger.info(f"WebSocket client disconnected: {websocket.client}")
    except Exception as exc:
        logger.warning(f"WebSocket error: {exc}")
        await websocket.close()

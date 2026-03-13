"""
FocusPulse — Notification Gate Router
POST /api/gate/slack      — Slack outgoing webhook endpoint
POST /api/gate/generic    — Generic webhook gate
GET  /api/gate/status     — Gate status + queue depth
POST /api/gate/flush      — Manually flush held messages
"""
import logging
from typing import Any

from fastapi import APIRouter, Depends, Request

from services.notification_gate import NotificationGate
from api.schemas import GateStatus

router = APIRouter()
logger = logging.getLogger(__name__)

# Module-level gate instance (singleton)
_gate = NotificationGate()


def get_gate() -> NotificationGate:
    return _gate


def get_collector(request: Request):
    return request.app.state.activity_collector


@router.post("/slack")
async def slack_gate(
    payload: dict[str, Any],
    collector=Depends(get_collector),
    gate: NotificationGate = Depends(get_gate),
):
    """
    Slack outgoing webhook endpoint.
    Configure your Slack app to POST here instead of the original endpoint.
    FocusPulse will hold or pass the message based on current focus score.
    """
    result = await gate.handle_incoming(
        payload=payload,
        source="slack",
        current_score=collector.current_score,
    )
    return result


@router.post("/generic")
async def generic_gate(
    payload: dict[str, Any],
    source: str = "unknown",
    collector=Depends(get_collector),
    gate: NotificationGate = Depends(get_gate),
):
    """Generic webhook gate for any notification source."""
    result = await gate.handle_incoming(
        payload=payload,
        source=source,
        current_score=collector.current_score,
    )
    return result


@router.get("/status", response_model=GateStatus)
async def gate_status(gate: NotificationGate = Depends(get_gate)):
    """Return current gate status and queue depth."""
    return GateStatus(
        enabled=True,
        queue_depth=gate.queue_depth,
        total_gated=gate.total_gated,
    )


@router.post("/flush")
async def flush_queue(gate: NotificationGate = Depends(get_gate)):
    """Manually flush all held messages — deliver them now."""
    results = await gate.flush_queue()
    return {"flushed": len(results), "results": results}

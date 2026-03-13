"""
FocusPulse — Notification Gate Service

Intercepts incoming Slack / webhook notifications and either:
- Passes them through immediately (if not in flow state)
- Queues them for later delivery (if in flow state)
- Optionally sends a "user is focused" auto-response

All gated messages are stored and delivered when focus drops below the threshold.
"""
import asyncio
import logging
from datetime import datetime
from typing import Any
import httpx

from core.config import settings

logger = logging.getLogger(__name__)


class GatedMessage:
    """A message that was intercepted and held."""

    def __init__(self, payload: dict[str, Any], source: str, received_at: datetime):
        self.payload = payload
        self.source = source
        self.received_at = received_at
        self.delivered = False


class NotificationGate:
    """
    Manages the queue of held notifications and handles delivery.
    Thread-safe via asyncio Queue.
    """

    def __init__(self):
        self._queue: asyncio.Queue[GatedMessage] = asyncio.Queue()
        self._held_messages: list[GatedMessage] = []
        self._total_gated = 0

    @property
    def queue_depth(self) -> int:
        return len(self._held_messages)

    @property
    def total_gated(self) -> int:
        return self._total_gated

    async def handle_incoming(
        self,
        payload: dict[str, Any],
        source: str,
        current_score: float,
    ) -> dict[str, Any]:
        """
        Process an incoming notification.
        Returns a response dict with action taken.
        """
        is_focused = current_score >= settings.flow_threshold

        if not settings.slack_gate_enabled or not is_focused:
            # Pass through
            logger.debug(f"Gate PASS: score={current_score:.2f} source={source}")
            return {
                "action": "pass",
                "score": current_score,
                "message": "Notification delivered",
            }

        # Gate it
        msg = GatedMessage(
            payload=payload,
            source=source,
            received_at=datetime.utcnow(),
        )
        self._held_messages.append(msg)
        self._total_gated += 1
        logger.info(
            f"Gate HOLD: score={current_score:.2f} queue_depth={self.queue_depth}"
        )

        # Optionally send an auto-response
        response_text = (
            f"🧠 *FocusPulse*: This person is in a deep focus session "
            f"(score: {current_score:.0%}). Your message has been queued "
            f"and will be delivered when they take a break."
        )

        return {
            "action": "gated",
            "score": current_score,
            "queue_depth": self.queue_depth,
            "auto_response": response_text,
        }

    async def flush_queue(self) -> list[dict]:
        """
        Deliver all held messages now (called when focus drops).
        Returns list of delivery results.
        """
        if not self._held_messages:
            return []

        results = []
        pending = [m for m in self._held_messages if not m.delivered]
        logger.info(f"Flushing {len(pending)} gated messages")

        for msg in pending:
            try:
                result = await self._deliver(msg)
                msg.delivered = True
                results.append(result)
            except Exception as exc:
                logger.warning(f"Failed to deliver gated message: {exc}")
                results.append({"status": "error", "error": str(exc)})

        # Clear delivered messages
        self._held_messages = [m for m in self._held_messages if not m.delivered]
        return results

    async def _deliver(self, msg: GatedMessage) -> dict:
        """Re-deliver a gated message to its original webhook."""
        if msg.source == "slack" and settings.slack_webhook_url:
            payload = msg.payload.copy()
            # Prepend a note
            wait_min = int(
                (datetime.utcnow() - msg.received_at).total_seconds() / 60
            )
            if isinstance(payload.get("text"), str):
                payload["text"] = (
                    f"_(Delivered after {wait_min}m — held by FocusPulse)_\n"
                    + payload["text"]
                )
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(settings.slack_webhook_url, json=payload)
                resp.raise_for_status()
            return {"status": "delivered", "source": msg.source}

        # Generic pass-through (log only if no webhook configured)
        logger.info(f"[Gate] Delivering held message from {msg.source}: {msg.payload}")
        return {"status": "logged", "source": msg.source}

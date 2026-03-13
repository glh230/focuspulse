"""
FocusPulse — Focus Scorer Service

Aggregates raw activity samples into meaningful focus metrics:
- Current score and state
- Session detection (contiguous flow blocks)
- Daily heatmap data
- Focus streak tracking
"""
import logging
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.activity import ActivitySample
from models.focus_session import FocusSession

logger = logging.getLogger(__name__)


class FocusScorer:
    """
    Derives higher-level focus insights from raw ActivitySample data.
    """

    def __init__(
        self,
        flow_threshold: float = 0.72,
        fatigue_threshold: float = 0.30,
    ):
        self.flow_threshold = flow_threshold
        self.fatigue_threshold = fatigue_threshold
        # Track current open session
        self._active_session_id: Optional[int] = None
        self._session_start: Optional[datetime] = None
        self._session_scores: list[float] = []

    async def process_sample(self, score: float, state: str, db: AsyncSession):
        """
        Called after each ActivitySample is saved.
        Manages session open/close transitions.
        """
        now = datetime.utcnow()

        if state == "flow":
            if self._active_session_id is None:
                # Start a new focus session
                session = FocusSession(
                    started_at=now,
                    avg_score=score,
                    peak_score=score,
                    quality="shallow",
                )
                db.add(session)
                await db.flush()
                self._active_session_id = session.id
                self._session_start = now
                self._session_scores = [score]
                logger.info(f"Focus session #{session.id} started")
            else:
                # Update ongoing session
                self._session_scores.append(score)
                session = await db.get(FocusSession, self._active_session_id)
                if session:
                    session.avg_score = sum(self._session_scores) / len(self._session_scores)
                    session.peak_score = max(self._session_scores)
        else:
            if self._active_session_id is not None:
                # Close the active session
                session = await db.get(FocusSession, self._active_session_id)
                if session:
                    session.ended_at = now
                    duration = int((now - self._session_start).total_seconds())
                    session.duration_sec = duration
                    avg = sum(self._session_scores) / max(len(self._session_scores), 1)
                    session.avg_score = round(avg, 4)
                    session.quality = self._classify_quality(duration, avg)
                    logger.info(
                        f"Focus session #{session.id} ended: "
                        f"duration={duration}s quality={session.quality}"
                    )
                self._active_session_id = None
                self._session_start = None
                self._session_scores = []

        await db.commit()

    @staticmethod
    def _classify_quality(duration_sec: int, avg_score: float) -> str:
        """Classify session quality based on duration and average score."""
        if duration_sec >= 1800 and avg_score >= 0.80:
            return "deep"
        elif duration_sec >= 600 and avg_score >= 0.65:
            return "shallow"
        else:
            return "interrupted"

    async def get_heatmap(
        self, db: AsyncSession, hours: int = 24
    ) -> list[dict]:
        """
        Return per-15-minute focus averages for the last N hours.
        Used by the frontend timeline heatmap.
        """
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        result = await db.execute(
            select(ActivitySample)
            .where(ActivitySample.timestamp >= cutoff)
            .order_by(ActivitySample.timestamp)
        )
        samples = result.scalars().all()

        # Bucket into 15-minute slots
        buckets: dict[str, list[float]] = {}
        for s in samples:
            # Round down to 15-minute bucket
            slot_min = (s.timestamp.minute // 15) * 15
            key = s.timestamp.replace(minute=slot_min, second=0, microsecond=0)
            key_str = key.isoformat()
            buckets.setdefault(key_str, []).append(s.raw_score)

        return [
            {
                "timestamp": ts,
                "avg_score": round(sum(v) / len(v), 4),
                "count": len(v),
            }
            for ts, v in sorted(buckets.items())
        ]

    async def get_daily_stats(self, db: AsyncSession) -> dict:
        """Compute today's aggregate focus statistics."""
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        result = await db.execute(
            select(
                func.avg(ActivitySample.raw_score).label("avg_score"),
                func.max(ActivitySample.raw_score).label("peak_score"),
                func.count(ActivitySample.id).label("sample_count"),
            ).where(ActivitySample.timestamp >= today_start)
        )
        row = result.fetchone()

        sessions_result = await db.execute(
            select(func.count(FocusSession.id)).where(
                FocusSession.started_at >= today_start
            )
        )
        session_count = sessions_result.scalar() or 0

        deep_result = await db.execute(
            select(func.sum(FocusSession.duration_sec)).where(
                FocusSession.started_at >= today_start,
                FocusSession.quality == "deep",
            )
        )
        deep_seconds = deep_result.scalar() or 0

        return {
            "avg_score": round(row.avg_score or 0.0, 4),
            "peak_score": round(row.peak_score or 0.0, 4),
            "sample_count": row.sample_count or 0,
            "focus_sessions_today": session_count,
            "deep_work_seconds": deep_seconds,
        }

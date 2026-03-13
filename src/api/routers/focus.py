"""
FocusPulse — Focus Router
GET /api/focus/score     — Current score + state
GET /api/focus/history   — Historical scores
GET /api/focus/heatmap   — 15-min bucketed heatmap data
GET /api/focus/stats     — Daily summary stats
"""
from fastapi import APIRouter, Depends, Request, Query
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from models.activity import ActivitySample
from services.focus_scorer import FocusScorer
from api.schemas import FocusScore, FocusHistory, HeatmapPoint, DailyStats

router = APIRouter()


def get_collector(request: Request):
    return request.app.state.activity_collector


def get_scorer(request: Request):
    return request.app.state.focus_scorer


@router.get("/score", response_model=FocusScore)
async def get_focus_score(collector=Depends(get_collector)):
    """Return the current live focus score and state label."""
    return FocusScore(
        score=collector.current_score,
        state=collector.current_state,
    )


@router.get("/history", response_model=list[FocusHistory])
async def get_focus_history(
    hours: int = Query(default=8, ge=1, le=168),
    db: AsyncSession = Depends(get_db),
):
    """Return raw activity samples for the last N hours."""
    from datetime import datetime, timedelta

    cutoff = datetime.utcnow() - timedelta(hours=hours)
    result = await db.execute(
        select(ActivitySample)
        .where(ActivitySample.timestamp >= cutoff)
        .order_by(desc(ActivitySample.timestamp))
        .limit(1000)
    )
    samples = result.scalars().all()
    return [
        FocusHistory(
            timestamp=s.timestamp,
            score=s.raw_score,
            state=s.state_label,
            cpu_percent=s.cpu_percent,
            idle_seconds=s.idle_seconds,
        )
        for s in samples
    ]


@router.get("/heatmap", response_model=list[HeatmapPoint])
async def get_heatmap(
    hours: int = Query(default=24, ge=1, le=168),
    db: AsyncSession = Depends(get_db),
    scorer: FocusScorer = Depends(get_scorer),
):
    """Return 15-minute bucketed focus averages for heatmap visualization."""
    data = await scorer.get_heatmap(db, hours=hours)
    return [HeatmapPoint(**d) for d in data]


@router.get("/stats", response_model=DailyStats)
async def get_daily_stats(
    db: AsyncSession = Depends(get_db),
    scorer: FocusScorer = Depends(get_scorer),
):
    """Return aggregated focus statistics for today."""
    stats = await scorer.get_daily_stats(db)
    return DailyStats(**stats)

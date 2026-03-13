"""
FocusPulse — Sessions Router
GET /api/sessions         — List focus sessions
GET /api/sessions/{id}    — Get session detail
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from models.focus_session import FocusSession
from api.schemas import FocusSessionOut

router = APIRouter()


@router.get("", response_model=list[FocusSessionOut])
async def list_sessions(
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """Return recent focus sessions."""
    result = await db.execute(
        select(FocusSession).order_by(desc(FocusSession.started_at)).limit(limit)
    )
    sessions = result.scalars().all()
    return [FocusSessionOut.model_validate(s) for s in sessions]


@router.get("/{session_id}", response_model=FocusSessionOut)
async def get_session(session_id: int, db: AsyncSession = Depends(get_db)):
    """Return detail for a specific focus session."""
    from fastapi import HTTPException

    session = await db.get(FocusSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return FocusSessionOut.model_validate(session)

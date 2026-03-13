"""
FocusPulse — Calendar Router
POST /api/calendar/sync   — Trigger a calendar sync
GET  /api/calendar/events — List upcoming calendar events
"""
import logging
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.config import settings
from models.calendar_event import CalendarEvent
from api.schemas import CalendarEventOut

router = APIRouter()
logger = logging.getLogger(__name__)


async def _sync_google_calendar(db: AsyncSession) -> int:
    """
    Sync events from Google Calendar.
    Returns number of events upserted.
    Requires GOOGLE_CALENDAR_CREDENTIALS to be set in .env.
    """
    if not settings.google_calendar_credentials:
        raise HTTPException(
            status_code=503,
            detail=(
                "Google Calendar credentials not configured. "
                "Set GOOGLE_CALENDAR_CREDENTIALS in .env. "
                "See docs/calendar-setup.md for instructions."
            ),
        )

    try:
        # Lazy import to avoid hard dependency if not configured
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        import json

        with open(settings.google_calendar_credentials) as f:
            creds_data = json.load(f)

        creds = Credentials.from_authorized_user_info(creds_data)
        service = build("calendar", "v3", credentials=creds)

        now = datetime.utcnow()
        time_min = now.isoformat() + "Z"
        time_max = (now + timedelta(days=7)).isoformat() + "Z"

        events_result = (
            service.events()
            .list(
                calendarId=settings.google_calendar_id,
                timeMin=time_min,
                timeMax=time_max,
                singleEvents=True,
                orderBy="startTime",
            )
            .execute()
        )

        events = events_result.get("items", [])
        upserted = 0

        for event in events:
            ext_id = event.get("id", "")
            start_raw = event.get("start", {})
            end_raw = event.get("end", {})

            start_dt = datetime.fromisoformat(
                start_raw.get("dateTime", start_raw.get("date", now.isoformat()))
                .replace("Z", "+00:00")
            ).replace(tzinfo=None)
            end_raw_str = end_raw.get("dateTime", end_raw.get("date", now.isoformat()))
            end_dt = datetime.fromisoformat(
                end_raw_str.replace("Z", "+00:00")
            ).replace(tzinfo=None)

            title = event.get("summary", "Untitled")
            description = event.get("description", "")

            # Heuristic: detect focus blocks
            title_lower = title.lower()
            is_focus = any(
                kw in title_lower
                for kw in ["focus", "deep work", "no meetings", "heads down", "dnd"]
            )
            is_meeting = any(
                kw in title_lower
                for kw in ["meeting", "sync", "standup", "call", "interview", "1:1"]
            )

            # Upsert
            result = await db.execute(
                select(CalendarEvent).where(CalendarEvent.external_id == ext_id)
            )
            existing = result.scalar_one_or_none()

            if existing:
                existing.title = title
                existing.start_time = start_dt
                existing.end_time = end_dt
                existing.is_focus_block = is_focus
                existing.is_meeting = is_meeting
                existing.description = description
                existing.synced_at = datetime.utcnow()
            else:
                db.add(
                    CalendarEvent(
                        external_id=ext_id,
                        title=title,
                        start_time=start_dt,
                        end_time=end_dt,
                        is_focus_block=is_focus,
                        is_meeting=is_meeting,
                        description=description,
                    )
                )
            upserted += 1

        await db.commit()
        logger.info(f"Calendar sync: upserted {upserted} events")
        return upserted

    except ImportError:
        raise HTTPException(
            status_code=503,
            detail="google-api-python-client not installed. Run: pip install google-api-python-client",  # noqa: E501
        )
    except Exception as exc:
        logger.error(f"Calendar sync error: {exc}")
        raise HTTPException(status_code=500, detail=f"Calendar sync failed: {exc}")


@router.post("/sync")
async def sync_calendar(db: AsyncSession = Depends(get_db)):
    """Trigger a calendar sync from Google Calendar."""
    count = await _sync_google_calendar(db)
    return {"synced": count}


@router.get("/events", response_model=list[CalendarEventOut])
async def list_events(
    hours_ahead: int = 24,
    db: AsyncSession = Depends(get_db),
):
    """List upcoming calendar events."""
    now = datetime.utcnow()
    cutoff = now + timedelta(hours=hours_ahead)

    result = await db.execute(
        select(CalendarEvent)
        .where(CalendarEvent.start_time >= now, CalendarEvent.start_time <= cutoff)
        .order_by(CalendarEvent.start_time)
    )
    events = result.scalars().all()
    return [CalendarEventOut.model_validate(e) for e in events]

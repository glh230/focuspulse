"""
FocusPulse — Calendar Event ORM Model
Stores synced calendar events for context-aware focus gating.
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import Boolean, Integer, String, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class CalendarEvent(Base):
    __tablename__ = "calendar_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    external_id: Mapped[str] = mapped_column(String(256), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(256))
    start_time: Mapped[datetime] = mapped_column(DateTime, index=True)
    end_time: Mapped[datetime] = mapped_column(DateTime)
    # Is this a "deep work" block the user scheduled intentionally?
    is_focus_block: Mapped[bool] = mapped_column(Boolean, default=False)
    # Is this a meeting (should allow interruptions)?
    is_meeting: Mapped[bool] = mapped_column(Boolean, default=False)
    synced_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    description: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)

    def __repr__(self) -> str:
        return f"<CalendarEvent '{self.title}' {self.start_time} – {self.end_time}>"

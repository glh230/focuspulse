"""
FocusPulse — Focus Session ORM Model
A session is a contiguous block of focused work (above flow_threshold).
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import Float, Integer, String, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class FocusSession(Base):
    __tablename__ = "focus_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    # Duration in seconds (populated when session ends)
    duration_sec: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    # Average focus score over the session
    avg_score: Mapped[float] = mapped_column(Float, default=0.0)
    # Peak score reached
    peak_score: Mapped[float] = mapped_column(Float, default=0.0)
    # How many interruptions were gated (blocked by FocusPulse)
    gated_interruptions: Mapped[int] = mapped_column(Integer, default=0)
    # Session quality label: "deep", "shallow", "interrupted"
    quality: Mapped[str] = mapped_column(String(16), default="shallow")

    def __repr__(self) -> str:
        return (
            f"<FocusSession id={self.id} "
            f"started={self.started_at} duration={self.duration_sec}s quality={self.quality}>"
        )

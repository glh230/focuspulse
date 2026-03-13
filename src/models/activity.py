"""
FocusPulse — Activity Sample ORM Model
Stores raw activity snapshots (CPU/idle time, active window hints).
"""
from datetime import datetime
from sqlalchemy import Float, Integer, String, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class ActivitySample(Base):
    __tablename__ = "activity_samples"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), index=True
    )
    # Idle seconds since last input (from psutil or OS query)
    idle_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    # Process CPU usage % (main process) — proxy for "actively typing/computing"
    cpu_percent: Mapped[float] = mapped_column(Float, default=0.0)
    # Number of active processes (crude measure of multitasking)
    process_count: Mapped[int] = mapped_column(Integer, default=0)
    # Raw focus score for this sample (computed by FocusScorer)
    raw_score: Mapped[float] = mapped_column(Float, default=0.5)
    # Human-readable state label: "flow" | "working" | "idle" | "break"
    state_label: Mapped[str] = mapped_column(String(16), default="working")

    def __repr__(self) -> str:
        return (
            f"<ActivitySample id={self.id} "
            f"ts={self.timestamp} score={self.raw_score:.2f} state={self.state_label}>"
        )

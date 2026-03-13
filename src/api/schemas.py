"""
FocusPulse — Pydantic Schemas (request/response models)
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class FocusScore(BaseModel):
    score: float
    state: str


class FocusHistory(BaseModel):
    timestamp: datetime
    score: float
    state: str
    cpu_percent: float
    idle_seconds: float


class HeatmapPoint(BaseModel):
    timestamp: str
    avg_score: float
    count: int


class DailyStats(BaseModel):
    avg_score: float
    peak_score: float
    sample_count: int
    focus_sessions_today: int
    deep_work_seconds: int


class FocusSessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    started_at: datetime
    ended_at: Optional[datetime]
    duration_sec: Optional[int]
    avg_score: float
    peak_score: float
    gated_interruptions: int
    quality: str


class CalendarEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    start_time: datetime
    end_time: datetime
    is_focus_block: bool
    is_meeting: bool


class GateStatus(BaseModel):
    enabled: bool
    queue_depth: int
    total_gated: int

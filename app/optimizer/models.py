"""Data models for optimizer results."""

from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel


class ScheduleChange(BaseModel):
    """A proposed change to a meeting time."""
    meeting_id: str
    report_id: str
    new_start: datetime  # UTC
    new_end: datetime     # UTC


class Recommendation(BaseModel):
    """A recommended schedule, possibly containing multiple meeting moves."""
    rank: int
    changes: list[ScheduleChange]
    confidence: float
    bitstring: str = ""
    sample_count: int = 0
    meetings_scheduled: int = 0
    source: str = "quantum"  # "quantum" or "classical"
    status: str = "pending"  # "pending", "approved", "rejected", "applied"
    id: str = ""

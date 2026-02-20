from __future__ import annotations

from datetime import datetime, time
from pydantic import BaseModel


class UserProfile(BaseModel):
    """A team member with timezone info."""
    id: str
    name: str
    email: str
    timezone: str  # IANA timezone ID, e.g. "America/Toronto"
    working_start: time = time(9, 0)  # Local time
    working_end: time = time(18, 0)   # Local time


class CalendarEvent(BaseModel):
    """A calendar event (all times in UTC)."""
    id: str
    title: str
    start: datetime  # UTC
    end: datetime     # UTC
    attendees: list[str]  # User IDs
    is_one_on_one: bool = False
    recurring: bool = False


class TimeBlock(BaseModel):
    """A 15-minute time block in UTC."""
    start: datetime  # UTC
    end: datetime     # UTC


class Availability(BaseModel):
    """Free/busy info for a user on a given day."""
    user_id: str
    date: datetime
    busy_blocks: list[TimeBlock]
    free_blocks: list[TimeBlock]


class OneOnOne(BaseModel):
    """A 1:1 meeting between manager and report."""
    id: str
    manager_id: str
    report_id: str
    title: str
    duration_minutes: int = 30
    current_slot: TimeBlock | None = None  # Current scheduled time (UTC)
    is_conflicted: bool = False


class CandidateSlot(BaseModel):
    """A candidate time slot for rescheduling a meeting."""
    meeting_id: str
    slot: TimeBlock
    report_id: str
    manager_id: str

    @property
    def node_label(self) -> str:
        return f"{self.meeting_id}@{self.slot.start.strftime('%a_%H:%M')}"

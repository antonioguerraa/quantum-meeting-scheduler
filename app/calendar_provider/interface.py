from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from .schemas import CalendarEvent, OneOnOne, TimeBlock, UserProfile


class CalendarProvider(ABC):
    """Abstract interface for calendar data access."""

    @abstractmethod
    def get_team(self) -> list[UserProfile]:
        """Return all team members (manager + reports)."""
        ...

    @abstractmethod
    def get_manager(self) -> UserProfile:
        """Return the manager's profile."""
        ...

    @abstractmethod
    def get_events(
        self, user_id: str, start: datetime, end: datetime
    ) -> list[CalendarEvent]:
        """Return events for a user in a UTC time range."""
        ...

    @abstractmethod
    def get_one_on_ones(self) -> list[OneOnOne]:
        """Return all manager 1:1 meetings with conflict status."""
        ...

    @abstractmethod
    def get_busy_blocks(
        self, user_id: str, start: datetime, end: datetime
    ) -> list[TimeBlock]:
        """Return busy time blocks for a user in a UTC range."""
        ...

    @abstractmethod
    def move_event(self, event_id: str, new_start: datetime, new_end: datetime) -> bool:
        """Move an event to a new time. Returns True on success."""
        ...

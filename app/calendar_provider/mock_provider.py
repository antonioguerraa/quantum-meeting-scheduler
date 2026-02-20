from __future__ import annotations

from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from .interface import CalendarProvider
from .schemas import CalendarEvent, OneOnOne, TimeBlock, UserProfile

# ---------- Team Data (multi-timezone) ----------

TEAM = [
    UserProfile(
        id="jey", name="Jey", email="jey@company.com",
        timezone="America/Toronto",
        working_start=time(9, 0), working_end=time(18, 0),
    ),
    UserProfile(
        id="sayb", name="Sayb", email="sayb@company.com",
        timezone="Europe/Paris",
        working_start=time(9, 0), working_end=time(18, 0),
    ),
    UserProfile(
        id="justin", name="Justin", email="justin@company.com",
        timezone="America/Chicago",
        working_start=time(9, 0), working_end=time(17, 0),
    ),
    UserProfile(
        id="eoin", name="Eoin", email="eoin@company.com",
        timezone="Europe/Dublin",
        working_start=time(9, 0), working_end=time(18, 0),
    ),
    UserProfile(
        id="antonio", name="Antonio", email="antonio@company.com",
        timezone="Europe/Madrid",
        working_start=time(9, 0), working_end=time(18, 0),
    ),
    UserProfile(
        id="tanya", name="Tanya", email="tanya@company.com",
        timezone="America/New_York",
        working_start=time(9, 0), working_end=time(18, 0),
    ),
    UserProfile(
        id="felipe", name="Felipe", email="felipe@company.com",
        timezone="America/Sao_Paulo",
        working_start=time(9, 0), working_end=time(18, 0),
    ),
]


def _next_monday() -> datetime:
    """Return the next Monday at midnight UTC."""
    now = datetime.now(timezone.utc)
    days_ahead = (7 - now.weekday()) % 7
    if days_ahead == 0:
        days_ahead = 7
    monday = now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=days_ahead)
    return monday


def _utc(year: int, month: int, day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=timezone.utc)


def _build_mock_events(base: datetime) -> list[CalendarEvent]:
    """Build a week of mock events starting from base (Monday 00:00 UTC)."""
    events: list[CalendarEvent] = []

    # ---------- Existing 1:1s (some conflicted) ----------

    # Sayb 1:1 — currently at Tue 15:00 UTC (10am EST / 4pm CET) — CONFLICTED
    events.append(CalendarEvent(
        id="1on1-sayb", title="1:1 Jey ↔ Sayb",
        start=base + timedelta(days=1, hours=15),
        end=base + timedelta(days=1, hours=15, minutes=30),
        attendees=["jey", "sayb"], is_one_on_one=True, recurring=True,
    ))
    # Conflict: team standup at same time
    events.append(CalendarEvent(
        id="standup-tue", title="Team Standup",
        start=base + timedelta(days=1, hours=15),
        end=base + timedelta(days=1, hours=15, minutes=30),
        attendees=["jey", "sayb", "justin", "tanya"],
    ))

    # Eoin 1:1 — currently Wed 14:30 UTC (9:30am EST / 2:30pm GMT) — CONFLICTED
    events.append(CalendarEvent(
        id="1on1-eoin", title="1:1 Jey ↔ Eoin",
        start=base + timedelta(days=2, hours=14, minutes=30),
        end=base + timedelta(days=2, hours=15),
        attendees=["jey", "eoin"], is_one_on_one=True, recurring=True,
    ))
    # Conflict: client call overlaps
    events.append(CalendarEvent(
        id="client-call-wed", title="Client Call",
        start=base + timedelta(days=2, hours=14),
        end=base + timedelta(days=2, hours=15),
        attendees=["jey", "antonio"],
    ))

    # Antonio 1:1 — currently Thu 16:00 UTC (11am EST / 5pm CET) — CONFLICTED
    events.append(CalendarEvent(
        id="1on1-antonio", title="1:1 Jey ↔ Antonio",
        start=base + timedelta(days=3, hours=16),
        end=base + timedelta(days=3, hours=16, minutes=30),
        attendees=["jey", "antonio"], is_one_on_one=True, recurring=True,
    ))
    # Conflict: sprint review at same time
    events.append(CalendarEvent(
        id="sprint-review", title="Sprint Review",
        start=base + timedelta(days=3, hours=15, minutes=30),
        end=base + timedelta(days=3, hours=16, minutes=30),
        attendees=["jey", "sayb", "justin", "antonio", "tanya"],
    ))

    # ---------- Non-conflicted 1:1s ----------

    # Justin 1:1 — Mon 16:00 UTC (11am EST / 10am CST)
    events.append(CalendarEvent(
        id="1on1-justin", title="1:1 Jey ↔ Justin",
        start=base + timedelta(hours=16),
        end=base + timedelta(hours=16, minutes=30),
        attendees=["jey", "justin"], is_one_on_one=True, recurring=True,
    ))

    # Tanya 1:1 — Mon 18:00 UTC (1pm EST)
    events.append(CalendarEvent(
        id="1on1-tanya", title="1:1 Jey ↔ Tanya",
        start=base + timedelta(hours=18),
        end=base + timedelta(hours=18, minutes=30),
        attendees=["jey", "tanya"], is_one_on_one=True, recurring=True,
    ))

    # Felipe 1:1 — Tue 17:00 UTC (12pm EST / 2pm BRT)
    events.append(CalendarEvent(
        id="1on1-felipe", title="1:1 Jey ↔ Felipe",
        start=base + timedelta(days=1, hours=17),
        end=base + timedelta(days=1, hours=17, minutes=30),
        attendees=["jey", "felipe"], is_one_on_one=True, recurring=True,
    ))

    # ---------- Other meetings (create busy blocks) ----------

    # Mon: team lunch 17:00-18:00 UTC (12pm-1pm EST)
    events.append(CalendarEvent(
        id="team-lunch", title="Team Lunch",
        start=base + timedelta(hours=17),
        end=base + timedelta(hours=18),
        attendees=["jey", "tanya", "justin"],
    ))

    # Tue: design review 16:00-16:30 UTC
    events.append(CalendarEvent(
        id="design-review", title="Design Review",
        start=base + timedelta(days=1, hours=16),
        end=base + timedelta(days=1, hours=16, minutes=30),
        attendees=["jey", "sayb", "antonio"],
    ))

    # Wed: team standup 15:00-15:30 UTC
    events.append(CalendarEvent(
        id="standup-wed", title="Team Standup",
        start=base + timedelta(days=2, hours=15),
        end=base + timedelta(days=2, hours=15, minutes=30),
        attendees=["jey", "eoin", "sayb", "justin"],
    ))

    # Thu: planning 14:00-15:00 UTC
    events.append(CalendarEvent(
        id="planning", title="Sprint Planning",
        start=base + timedelta(days=3, hours=14),
        end=base + timedelta(days=3, hours=15),
        attendees=["jey", "sayb", "justin", "eoin", "antonio", "tanya", "felipe"],
    ))

    # Fri: retro 15:00-16:00 UTC
    events.append(CalendarEvent(
        id="retro", title="Retrospective",
        start=base + timedelta(days=4, hours=15),
        end=base + timedelta(days=4, hours=16),
        attendees=["jey", "sayb", "justin", "eoin", "antonio", "tanya", "felipe"],
    ))

    return events


class MockCalendarProvider(CalendarProvider):
    """Calendar provider with realistic mock data for a multi-timezone team."""

    def __init__(self) -> None:
        self._base = _next_monday()
        self._events = _build_mock_events(self._base)
        self._team = {u.id: u for u in TEAM}

    def get_team(self) -> list[UserProfile]:
        return list(self._team.values())

    def get_manager(self) -> UserProfile:
        return self._team["jey"]

    def get_events(
        self, user_id: str, start: datetime, end: datetime
    ) -> list[CalendarEvent]:
        return [
            e for e in self._events
            if user_id in e.attendees and e.start < end and e.end > start
        ]

    def get_one_on_ones(self) -> list[OneOnOne]:
        manager = self.get_manager()
        ones: list[OneOnOne] = []
        for ev in self._events:
            if not ev.is_one_on_one:
                continue
            report_id = next(
                (a for a in ev.attendees if a != manager.id), None
            )
            if report_id is None:
                continue
            # Check conflict: any other event overlaps this one for the manager
            is_conflicted = any(
                other.id != ev.id
                and manager.id in other.attendees
                and other.start < ev.end
                and other.end > ev.start
                for other in self._events
            )
            ones.append(OneOnOne(
                id=ev.id,
                manager_id=manager.id,
                report_id=report_id,
                title=ev.title,
                duration_minutes=int((ev.end - ev.start).total_seconds() / 60),
                current_slot=TimeBlock(start=ev.start, end=ev.end),
                is_conflicted=is_conflicted,
            ))
        return ones

    def get_busy_blocks(
        self, user_id: str, start: datetime, end: datetime
    ) -> list[TimeBlock]:
        events = self.get_events(user_id, start, end)
        return [TimeBlock(start=e.start, end=e.end) for e in events]

    def move_event(self, event_id: str, new_start: datetime, new_end: datetime) -> bool:
        for ev in self._events:
            if ev.id == event_id:
                ev.start = new_start
                ev.end = new_end
                return True
        return False

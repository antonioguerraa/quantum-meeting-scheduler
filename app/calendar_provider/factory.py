from app.config import settings
from .interface import CalendarProvider
from .mock_provider import MockCalendarProvider


def get_calendar_provider() -> CalendarProvider:
    if settings.calendar_provider == "mock":
        return MockCalendarProvider()
    raise ValueError(f"Unknown calendar provider: {settings.calendar_provider}")

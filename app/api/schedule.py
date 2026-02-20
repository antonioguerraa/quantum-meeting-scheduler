"""Schedule API endpoints."""

from __future__ import annotations

from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.calendar_provider.factory import get_calendar_provider

router = APIRouter(prefix="/api/schedule", tags=["schedule"])
templates = Jinja2Templates(directory="app/templates")


@router.get("")
async def get_schedule():
    """Return the current schedule data as JSON."""
    provider = get_calendar_provider()
    manager = provider.get_manager()
    team = {u.id: u for u in provider.get_team()}
    one_on_ones = provider.get_one_on_ones()

    schedule = []
    for m in one_on_ones:
        report = team[m.report_id]
        tz = ZoneInfo(report.timezone)
        slot_info = None
        if m.current_slot:
            local_start = m.current_slot.start.astimezone(tz)
            manager_tz = ZoneInfo(manager.timezone)
            manager_local = m.current_slot.start.astimezone(manager_tz)
            slot_info = {
                "utc_start": m.current_slot.start.isoformat(),
                "utc_end": m.current_slot.end.isoformat(),
                "report_local": local_start.strftime("%I:%M %p %Z"),
                "manager_local": manager_local.strftime("%I:%M %p %Z"),
                "day": m.current_slot.start.strftime("%A"),
            }
        schedule.append({
            "id": m.id,
            "title": m.title,
            "report_id": m.report_id,
            "report_name": report.name,
            "report_timezone": report.timezone,
            "duration_minutes": m.duration_minutes,
            "is_conflicted": m.is_conflicted,
            "slot": slot_info,
        })

    return {"manager": manager.model_dump(), "meetings": schedule}

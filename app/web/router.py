"""HTML page routes."""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from zoneinfo import ZoneInfo

from app.calendar_provider.factory import get_calendar_provider

router = APIRouter(tags=["web"])
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Main dashboard page."""
    provider = get_calendar_provider()
    manager = provider.get_manager()
    team = {u.id: u for u in provider.get_team()}
    one_on_ones = provider.get_one_on_ones()

    meetings = []
    for m in one_on_ones:
        report = team[m.report_id]
        tz = ZoneInfo(report.timezone)
        mgr_tz = ZoneInfo(manager.timezone)
        slot_info = None
        if m.current_slot:
            slot_info = {
                "utc": m.current_slot.start.strftime("%a %H:%M UTC"),
                "report_local": m.current_slot.start.astimezone(tz).strftime("%I:%M %p %Z"),
                "manager_local": m.current_slot.start.astimezone(mgr_tz).strftime("%I:%M %p %Z"),
                "day": m.current_slot.start.strftime("%A"),
            }
        meetings.append({
            "id": m.id,
            "title": m.title,
            "report_name": report.name,
            "report_timezone": report.timezone,
            "is_conflicted": m.is_conflicted,
            "slot": slot_info,
        })

    reports = [u for u in provider.get_team() if u.id != manager.id]

    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "manager": manager,
            "meetings": meetings,
            "reports": reports,
            "conflicted_count": sum(1 for m in meetings if m["is_conflicted"]),
        },
    )

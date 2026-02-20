"""Recommendation API endpoints."""

from __future__ import annotations

import json
import uuid

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from zoneinfo import ZoneInfo

from app.calendar_provider.factory import get_calendar_provider
from app.db.engine import get_session
from app.db.models import RecommendationRecord
from app.optimizer.service import run_optimization

router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])
templates = Jinja2Templates(directory="app/templates")


@router.post("", response_class=HTMLResponse)
async def optimize(
    request: Request,
    session: AsyncSession = Depends(get_session),
):
    """Run both quantum and classical optimizers and return HTML fragment."""
    provider = get_calendar_provider()
    result = run_optimization(provider)
    team = {u.id: u for u in provider.get_team()}
    manager = provider.get_manager()

    run_id = str(uuid.uuid4())

    # Persist recommendations
    all_recs = []
    for rec in result.quantum_recommendations + result.classical_recommendations:
        rec.id = str(uuid.uuid4())
        record = RecommendationRecord(
            id=rec.id,
            source=rec.source,
            rank=rec.rank,
            confidence=rec.confidence,
            bitstring=rec.bitstring,
            sample_count=rec.sample_count,
            meetings_scheduled=rec.meetings_scheduled,
            changes_json=json.dumps([c.model_dump(mode="json") for c in rec.changes]),
            status="pending",
            run_id=run_id,
        )
        session.add(record)
        all_recs.append(rec)

    await session.commit()

    # Enrich changes with display info
    enriched_quantum = []
    for rec in result.quantum_recommendations[:3]:
        changes_display = []
        for ch in rec.changes:
            report = team.get(ch.report_id)
            if report:
                tz = ZoneInfo(report.timezone)
                mgr_tz = ZoneInfo(manager.timezone)
                changes_display.append({
                    "meeting_id": ch.meeting_id,
                    "report_name": report.name,
                    "report_local": ch.new_start.astimezone(tz).strftime("%a %I:%M %p %Z"),
                    "manager_local": ch.new_start.astimezone(mgr_tz).strftime("%a %I:%M %p %Z"),
                    "utc": ch.new_start.strftime("%a %H:%M UTC"),
                })
        enriched_quantum.append({
            "id": rec.id,
            "rank": rec.rank,
            "confidence": rec.confidence,
            "meetings_scheduled": rec.meetings_scheduled,
            "sample_count": rec.sample_count,
            "bitstring": rec.bitstring,
            "changes": changes_display,
            "source": rec.source,
        })

    enriched_classical = []
    for rec in result.classical_recommendations[:2]:
        changes_display = []
        for ch in rec.changes:
            report = team.get(ch.report_id)
            if report:
                tz = ZoneInfo(report.timezone)
                mgr_tz = ZoneInfo(manager.timezone)
                changes_display.append({
                    "meeting_id": ch.meeting_id,
                    "report_name": report.name,
                    "report_local": ch.new_start.astimezone(tz).strftime("%a %I:%M %p %Z"),
                    "manager_local": ch.new_start.astimezone(mgr_tz).strftime("%a %I:%M %p %Z"),
                    "utc": ch.new_start.strftime("%a %H:%M UTC"),
                })
        enriched_classical.append({
            "id": rec.id,
            "rank": rec.rank,
            "meetings_scheduled": rec.meetings_scheduled,
            "bitstring": rec.bitstring,
            "changes": changes_display,
            "source": rec.source,
        })

    return templates.TemplateResponse(
        "partials/results.html",
        {
            "request": request,
            "quantum_recs": enriched_quantum,
            "classical_recs": enriched_classical,
            "n_nodes": result.n_nodes,
            "n_edges": result.n_edges,
            "n_conflicted": result.n_conflicted_meetings,
            "quantum_time_ms": result.quantum_time_ms,
            "classical_time_ms": result.classical_time_ms,
            "conflict_graph_plot": result.conflict_graph_plot,
            "atom_register_plot": result.atom_register_plot,
            "pulse_sequence_plot": result.pulse_sequence_plot,
            "results_histogram_plot": result.results_histogram_plot,
            "register_validation": result.register_validation,
        },
    )


@router.patch("/{rec_id}/{action}", response_class=HTMLResponse)
async def update_recommendation(
    rec_id: str,
    action: str,
    request: Request,
    session: AsyncSession = Depends(get_session),
):
    """Approve or reject a recommendation."""
    if action not in ("approve", "reject"):
        return HTMLResponse("<span class='text-red-500'>Invalid action</span>", status_code=400)

    stmt = select(RecommendationRecord).where(RecommendationRecord.id == rec_id)
    result = await session.execute(stmt)
    record = result.scalar_one_or_none()

    if not record:
        return HTMLResponse("<span class='text-red-500'>Not found</span>", status_code=404)

    if action == "approve":
        record.status = "approved"
        # Apply the schedule changes
        provider = get_calendar_provider()
        changes = json.loads(record.changes_json)
        for ch in changes:
            from datetime import datetime
            provider.move_event(
                ch["meeting_id"],
                datetime.fromisoformat(ch["new_start"]),
                datetime.fromisoformat(ch["new_end"]),
            )
        record.status = "applied"
    else:
        record.status = "rejected"

    await session.commit()

    status_class = {
        "applied": "bg-green-100 text-green-800",
        "rejected": "bg-red-100 text-red-800",
        "approved": "bg-blue-100 text-blue-800",
    }.get(record.status, "bg-gray-100 text-gray-800")

    return HTMLResponse(
        f'<span class="px-3 py-1 rounded-full text-sm font-medium {status_class}">'
        f'{record.status.title()}</span>'
    )

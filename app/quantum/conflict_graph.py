"""Build a conflict graph from calendar data for quantum MIS optimization.

Nodes = candidate meeting placements (e.g., "Sayb's 1:1 at 10:00 Tuesday")
Edges = conflicts (same person busy at same time, or same meeting in multiple slots)
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import networkx as nx

from app.calendar_provider.schemas import (
    CandidateSlot,
    OneOnOne,
    TimeBlock,
    UserProfile,
)
from app.calendar_provider.interface import CalendarProvider


SLOT_DURATION = timedelta(minutes=30)
SLOT_STEP = timedelta(minutes=30)  # 30-min steps to keep candidate count manageable
MAX_CANDIDATES_PER_MEETING = 5  # Limit to keep within quantum simulation range


def _working_hours_utc(
    user: UserProfile, date_utc: datetime
) -> tuple[datetime, datetime]:
    """Convert a user's local working hours to UTC for a given UTC date.

    We use the UTC date as the "logical day" — i.e., the working hours
    for Monday are computed using the UTC Monday date in the user's local tz.
    """
    tz = ZoneInfo(user.timezone)
    # Use the UTC date as the logical day
    utc_date = date_utc.date()
    local_start = datetime.combine(utc_date, user.working_start, tzinfo=tz)
    local_end = datetime.combine(utc_date, user.working_end, tzinfo=tz)
    return local_start.astimezone(timezone.utc), local_end.astimezone(timezone.utc)


def _overlap_window(
    manager: UserProfile, report: UserProfile, date_utc: datetime
) -> tuple[datetime, datetime] | None:
    """Compute the UTC overlap window where both people are in working hours."""
    m_start, m_end = _working_hours_utc(manager, date_utc)
    r_start, r_end = _working_hours_utc(report, date_utc)
    overlap_start = max(m_start, r_start)
    overlap_end = min(m_end, r_end)
    if overlap_start >= overlap_end:
        return None
    return overlap_start, overlap_end


def _generate_candidate_slots(
    meeting: OneOnOne,
    manager: UserProfile,
    report: UserProfile,
    provider: CalendarProvider,
    week_start: datetime,
    week_end: datetime,
) -> list[CandidateSlot]:
    """Generate candidate time slots for a meeting within the scheduling window."""
    duration = timedelta(minutes=meeting.duration_minutes)
    candidates: list[CandidateSlot] = []

    # Get busy blocks for both parties
    manager_busy = provider.get_busy_blocks(manager.id, week_start, week_end)
    report_busy = provider.get_busy_blocks(report.id, week_start, week_end)

    # Iterate over each weekday in the window
    current_day = week_start
    while current_day < week_end:
        if current_day.weekday() >= 5:  # Skip weekends
            current_day += timedelta(days=1)
            continue

        window = _overlap_window(manager, report, current_day)
        if window is None:
            current_day += timedelta(days=1)
            continue

        win_start, win_end = window

        # Generate 15-min stepped slots within the overlap window
        slot_start = win_start
        while slot_start + duration <= win_end:
            slot_end = slot_start + duration
            slot = TimeBlock(start=slot_start, end=slot_end)

            # Check neither person is busy (excluding the meeting being rescheduled)
            manager_free = not any(
                b.start < slot_end and b.end > slot_start
                for b in manager_busy
                if not _is_same_meeting_block(b, meeting)
            )
            report_free = not any(
                b.start < slot_end and b.end > slot_start
                for b in report_busy
                if not _is_same_meeting_block(b, meeting)
            )

            if manager_free and report_free:
                candidates.append(CandidateSlot(
                    meeting_id=meeting.id,
                    slot=slot,
                    report_id=report.id,
                    manager_id=manager.id,
                ))

            slot_start += SLOT_STEP

        current_day += timedelta(days=1)

    return candidates


def _is_same_meeting_block(block: TimeBlock, meeting: OneOnOne) -> bool:
    """Check if a busy block corresponds to the meeting being rescheduled."""
    if meeting.current_slot is None:
        return False
    return block.start == meeting.current_slot.start and block.end == meeting.current_slot.end


def build_conflict_graph(
    provider: CalendarProvider,
    week_start: datetime | None = None,
) -> tuple[nx.Graph, list[CandidateSlot]]:
    """Build a conflict graph from calendar data.

    Returns:
        graph: NetworkX graph where nodes are candidate slot indices,
               edges connect conflicting candidates.
        candidates: List of CandidateSlot objects (node i = candidates[i]).
    """
    manager = provider.get_manager()
    team = {u.id: u for u in provider.get_team()}
    one_on_ones = provider.get_one_on_ones()

    # Default to next week
    if week_start is None:
        from app.calendar_provider.mock_provider import _next_monday
        week_start = _next_monday()
    week_end = week_start + timedelta(days=5)  # Mon-Fri

    # Only reschedule conflicted meetings
    conflicted = [m for m in one_on_ones if m.is_conflicted]

    # Generate all candidate slots (limited per meeting for tractable quantum sim)
    all_candidates: list[CandidateSlot] = []
    for meeting in conflicted:
        report = team[meeting.report_id]
        candidates = _generate_candidate_slots(
            meeting, manager, report, provider, week_start, week_end
        )
        # Limit candidates per meeting to keep problem size manageable
        all_candidates.extend(candidates[:MAX_CANDIDATES_PER_MEETING])

    # Build graph
    G = nx.Graph()
    for i, cand in enumerate(all_candidates):
        G.add_node(i, candidate=cand, label=cand.node_label)

    # Add edges for conflicts
    for i in range(len(all_candidates)):
        for j in range(i + 1, len(all_candidates)):
            ci = all_candidates[i]
            cj = all_candidates[j]

            # Conflict type 1: same meeting, different slots (can only pick one)
            if ci.meeting_id == cj.meeting_id:
                G.add_edge(i, j, conflict_type="same_meeting")
                continue

            # Conflict type 2: overlapping time for the manager
            if (ci.slot.start < cj.slot.end and ci.slot.end > cj.slot.start):
                G.add_edge(i, j, conflict_type="manager_overlap")
                continue

            # Conflict type 3: overlapping time for the same report
            if (ci.report_id == cj.report_id
                    and ci.slot.start < cj.slot.end
                    and ci.slot.end > cj.slot.start):
                G.add_edge(i, j, conflict_type="report_overlap")

    return G, all_candidates

"""Tests for the conflict graph builder."""

from datetime import datetime, timezone

from app.calendar_provider.mock_provider import MockCalendarProvider
from app.quantum.conflict_graph import (
    build_conflict_graph,
    _overlap_window,
    _working_hours_utc,
)


def test_overlap_window_est_cet():
    """Manager in EST, report in CET should have 3h overlap."""
    provider = MockCalendarProvider()
    team = {u.id: u for u in provider.get_team()}
    manager = team["jey"]   # America/Toronto (EST)
    report = team["sayb"]   # Europe/Paris (CET)

    date = datetime(2026, 2, 23, 0, 0, tzinfo=timezone.utc)
    result = _overlap_window(manager, report, date)
    assert result is not None
    start, end = result
    # Manager 14:00-23:00 UTC, Report 08:00-17:00 UTC → overlap 14:00-17:00
    assert start.hour == 14
    assert end.hour == 17


def test_overlap_window_same_timezone():
    """Manager and report in same timezone should have full overlap."""
    provider = MockCalendarProvider()
    team = {u.id: u for u in provider.get_team()}
    manager = team["jey"]   # America/Toronto
    report = team["tanya"]  # America/New_York (same offset)

    date = datetime(2026, 2, 23, 0, 0, tzinfo=timezone.utc)
    result = _overlap_window(manager, report, date)
    assert result is not None
    start, end = result
    # Full overlap: 14:00-23:00 UTC
    assert start.hour == 14
    assert end.hour == 23


def test_build_conflict_graph_has_nodes():
    """Conflict graph should have nodes for conflicted meetings."""
    provider = MockCalendarProvider()
    graph, candidates = build_conflict_graph(provider)

    assert graph.number_of_nodes() > 0
    assert len(candidates) > 0


def test_build_conflict_graph_has_edges():
    """Graph should have conflict edges."""
    provider = MockCalendarProvider()
    graph, candidates = build_conflict_graph(provider)

    assert graph.number_of_edges() > 0


def test_three_conflicted_meetings():
    """Should find candidates for all 3 conflicted meetings."""
    provider = MockCalendarProvider()
    graph, candidates = build_conflict_graph(provider)

    meeting_ids = {c.meeting_id for c in candidates}
    assert "1on1-sayb" in meeting_ids
    assert "1on1-eoin" in meeting_ids
    assert "1on1-antonio" in meeting_ids


def test_same_meeting_candidates_are_connected():
    """Candidates for the same meeting should have edges between them."""
    provider = MockCalendarProvider()
    graph, candidates = build_conflict_graph(provider)

    # Find two nodes for the same meeting
    from collections import defaultdict
    meeting_nodes = defaultdict(list)
    for i, c in enumerate(candidates):
        if i in graph.nodes():
            meeting_nodes[c.meeting_id].append(i)

    for mid, nodes in meeting_nodes.items():
        if len(nodes) >= 2:
            # First two nodes should be connected
            assert graph.has_edge(nodes[0], nodes[1]), \
                f"Same-meeting nodes {nodes[0]}, {nodes[1]} should be connected"

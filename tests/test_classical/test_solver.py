"""Tests for the classical OR-Tools solver."""

from app.calendar_provider.mock_provider import MockCalendarProvider
from app.quantum.conflict_graph import build_conflict_graph
from app.classical.solver import solve_classical


def test_classical_solver_finds_solution():
    """Classical solver should find an optimal solution."""
    provider = MockCalendarProvider()
    graph, candidates = build_conflict_graph(provider)

    results = solve_classical(graph, candidates)

    assert len(results) > 0
    best = results[0]
    assert best.source == "classical"
    assert best.confidence == 1.0  # Exact solver
    assert best.meetings_scheduled > 0


def test_classical_solver_schedules_all_conflicted():
    """Classical solver should resolve all 3 conflicted meetings."""
    provider = MockCalendarProvider()
    graph, candidates = build_conflict_graph(provider)

    results = solve_classical(graph, candidates)
    best = results[0]

    # Should schedule all 3 conflicted meetings
    assert best.meetings_scheduled == 3
    meeting_ids = {ch.meeting_id for ch in best.changes}
    assert "1on1-sayb" in meeting_ids
    assert "1on1-eoin" in meeting_ids
    assert "1on1-antonio" in meeting_ids


def test_classical_no_conflicts_in_solution():
    """Solution should not have overlapping meetings for the manager."""
    provider = MockCalendarProvider()
    graph, candidates = build_conflict_graph(provider)

    results = solve_classical(graph, candidates)
    best = results[0]

    # No two changes should overlap in time
    for i, c1 in enumerate(best.changes):
        for c2 in best.changes[i + 1:]:
            overlaps = c1.new_start < c2.new_end and c1.new_end > c2.new_start
            assert not overlaps, f"Solution has overlapping meetings: {c1} and {c2}"

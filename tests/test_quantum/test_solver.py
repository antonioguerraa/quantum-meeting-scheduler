"""Tests for the quantum solver."""

from app.calendar_provider.mock_provider import MockCalendarProvider
from app.quantum.conflict_graph import build_conflict_graph
from app.quantum.register_builder import graph_to_register
from app.quantum.pulse_sequences import build_qaa_sequence
from app.quantum.solver import solve_quantum, _is_independent_set


def test_is_independent_set():
    """Test independent set validation."""
    provider = MockCalendarProvider()
    graph, _ = build_conflict_graph(provider)

    # All zeros is always valid
    n = graph.number_of_nodes()
    assert _is_independent_set("0" * n, graph)

    # All ones is only valid if no edges
    if graph.number_of_edges() > 0:
        assert not _is_independent_set("1" * n, graph)


def test_quantum_solver_returns_results():
    """Quantum solver should return valid recommendations."""
    provider = MockCalendarProvider()
    graph, candidates = build_conflict_graph(provider)
    register = graph_to_register(graph)
    sequence = build_qaa_sequence(register, duration_ns=1000)  # Short for test

    results = solve_quantum(sequence, graph, candidates, n_shots=100)

    # Should find at least one valid solution
    assert len(results) > 0
    # Each result should have changes
    for rec in results:
        assert rec.source == "quantum"
        assert rec.confidence > 0

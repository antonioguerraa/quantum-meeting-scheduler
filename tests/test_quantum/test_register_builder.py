"""Tests for the atom register builder."""

from app.calendar_provider.mock_provider import MockCalendarProvider
from app.quantum.conflict_graph import build_conflict_graph
from app.quantum.register_builder import graph_to_register, validate_register


def test_register_has_correct_atom_count():
    """Register should have one atom per graph node."""
    provider = MockCalendarProvider()
    graph, candidates = build_conflict_graph(provider)
    register = graph_to_register(graph)

    assert len(register.qubits) == graph.number_of_nodes()


def test_register_validation():
    """Most conflicts should be within blockade radius."""
    provider = MockCalendarProvider()
    graph, candidates = build_conflict_graph(provider)
    register = graph_to_register(graph)
    validation = validate_register(graph, register)

    # At least some conflicts should be within blockade
    assert validation["conflicts_within_blockade"] > 0
    assert validation["n_atoms"] == graph.number_of_nodes()

"""Optimizer orchestration: calendar → graph → solve → recommendations.

Runs both quantum and classical solvers and returns combined results.
"""

from __future__ import annotations

import time
from collections import Counter
from dataclasses import dataclass, field

import networkx as nx

from app.calendar_provider.interface import CalendarProvider
from app.calendar_provider.schemas import CandidateSlot
from app.quantum.conflict_graph import build_conflict_graph
from app.quantum.register_builder import graph_to_register, validate_register
from app.quantum.pulse_sequences import build_qaa_sequence
from app.quantum.solver import solve_quantum, get_raw_counts
from app.quantum.visualizations import (
    plot_atom_register,
    plot_conflict_graph,
    plot_pulse_sequence,
    plot_results_histogram,
)
from app.classical.solver import solve_classical
from app.optimizer.models import Recommendation
from app.config import settings


@dataclass
class OptimizationResult:
    """Complete result from running both optimizers."""
    quantum_recommendations: list[Recommendation] = field(default_factory=list)
    classical_recommendations: list[Recommendation] = field(default_factory=list)
    graph: nx.Graph | None = None
    candidates: list[CandidateSlot] = field(default_factory=list)
    quantum_time_ms: float = 0
    classical_time_ms: float = 0
    # Visualization data (base64 PNGs)
    conflict_graph_plot: str = ""
    atom_register_plot: str = ""
    pulse_sequence_plot: str = ""
    results_histogram_plot: str = ""
    # Metadata
    n_nodes: int = 0
    n_edges: int = 0
    n_conflicted_meetings: int = 0
    register_validation: dict = field(default_factory=dict)
    raw_counts: Counter = field(default_factory=Counter)


def run_optimization(provider: CalendarProvider) -> OptimizationResult:
    """Run the full optimization pipeline.

    1. Build conflict graph from calendar data
    2. Map graph to atom register
    3. Build QAA pulse sequence
    4. Run quantum simulation
    5. Run classical solver
    6. Generate visualizations
    7. Return combined results
    """
    result = OptimizationResult()

    # Step 1: Build conflict graph
    graph, candidates = build_conflict_graph(provider)
    result.graph = graph
    result.candidates = candidates
    result.n_nodes = graph.number_of_nodes()
    result.n_edges = graph.number_of_edges()

    conflicted_meetings = {c.meeting_id for c in candidates}
    result.n_conflicted_meetings = len(conflicted_meetings)

    if result.n_nodes == 0:
        return result

    # Step 2: Map to atom register
    register = graph_to_register(graph)
    result.register_validation = validate_register(graph, register)

    # Step 3: Build pulse sequence
    sequence = build_qaa_sequence(register, duration_ns=settings.qaa_duration_ns)

    # Step 4: Quantum solve
    t0 = time.time()
    result.quantum_recommendations = solve_quantum(
        sequence, graph, candidates, n_shots=settings.quantum_shots
    )
    result.quantum_time_ms = (time.time() - t0) * 1000

    # Get raw counts for visualization
    result.raw_counts = get_raw_counts(sequence, n_shots=settings.quantum_shots)

    # Step 5: Classical solve
    t0 = time.time()
    result.classical_recommendations = solve_classical(graph, candidates)
    result.classical_time_ms = (time.time() - t0) * 1000

    # Step 6: Generate visualizations
    # Determine solution nodes from best quantum result
    solution_nodes = None
    if result.quantum_recommendations:
        best = result.quantum_recommendations[0]
        nodes = sorted(graph.nodes())
        solution_nodes = [nodes[i] for i, b in enumerate(best.bitstring) if b == "1"]

    result.conflict_graph_plot = plot_conflict_graph(graph, candidates, solution_nodes)
    result.atom_register_plot = plot_atom_register(register)
    result.pulse_sequence_plot = plot_pulse_sequence(sequence)
    result.results_histogram_plot = plot_results_histogram(
        result.raw_counts, graph, candidates
    )

    return result

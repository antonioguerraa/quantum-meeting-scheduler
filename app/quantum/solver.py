"""Quantum MIS solver using Pulser simulation.

Runs the pulse sequence on QutipBackendV2, samples bitstrings,
decodes them into meeting schedule recommendations.
"""

from __future__ import annotations

from collections import Counter

import networkx as nx
import numpy as np

from pulser import Sequence
from pulser_simulation import QutipEmulator

from app.calendar_provider.schemas import CandidateSlot
from app.optimizer.models import Recommendation, ScheduleChange


def _is_independent_set(bitstring: str, graph: nx.Graph) -> bool:
    """Check if a bitstring represents a valid independent set."""
    nodes = sorted(graph.nodes())
    selected = [nodes[i] for i, b in enumerate(bitstring) if b == "1"]
    for i, n1 in enumerate(selected):
        for n2 in selected[i + 1:]:
            if graph.has_edge(n1, n2):
                return False
    return True


def _decode_bitstring(
    bitstring: str,
    candidates: list[CandidateSlot],
    graph: nx.Graph,
) -> list[CandidateSlot]:
    """Decode a bitstring into selected candidate slots."""
    nodes = sorted(graph.nodes())
    selected = []
    for i, bit in enumerate(bitstring):
        if bit == "1" and i < len(candidates):
            node_idx = nodes[i]
            selected.append(candidates[node_idx])
    return selected


def solve_quantum(
    sequence: Sequence,
    graph: nx.Graph,
    candidates: list[CandidateSlot],
    n_shots: int = 1000,
) -> list[Recommendation]:
    """Run quantum simulation and decode results into recommendations.

    1. Simulate the pulse sequence using QutipBackendV2
    2. Sample bitstrings
    3. Filter for valid independent sets
    4. Decode selected slots into Recommendation objects
    5. Rank by frequency (most-sampled = highest confidence)
    """
    # Run simulation
    sim = QutipEmulator.from_sequence(sequence)
    results = sim.run()

    # Sample bitstrings
    counts = results.sample_final_state(n_shots)

    # Process results
    valid_solutions: list[tuple[str, int, list[CandidateSlot]]] = []

    for bitstring, count in counts.items():
        if not _is_independent_set(bitstring, graph):
            continue
        selected = _decode_bitstring(bitstring, candidates, graph)
        if selected:
            valid_solutions.append((bitstring, count, selected))

    # Sort by count (most sampled first), then by number of meetings scheduled
    valid_solutions.sort(key=lambda x: (-len(x[2]), -x[1]))

    # Convert to recommendations
    recommendations: list[Recommendation] = []
    for rank, (bitstring, count, selected) in enumerate(valid_solutions[:5]):
        changes = []
        for slot in selected:
            changes.append(ScheduleChange(
                meeting_id=slot.meeting_id,
                report_id=slot.report_id,
                new_start=slot.slot.start,
                new_end=slot.slot.end,
            ))

        confidence = count / n_shots
        recommendations.append(Recommendation(
            rank=rank + 1,
            changes=changes,
            confidence=confidence,
            bitstring=bitstring,
            sample_count=count,
            meetings_scheduled=len(selected),
            source="quantum",
        ))

    return recommendations


def get_raw_counts(
    sequence: Sequence,
    n_shots: int = 1000,
) -> Counter:
    """Run simulation and return raw bitstring counts (for visualization)."""
    sim = QutipEmulator.from_sequence(sequence)
    results = sim.run()
    return results.sample_final_state(n_shots)

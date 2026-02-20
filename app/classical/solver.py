"""Classical OR-Tools CP-SAT solver for meeting scheduling (baseline comparison)."""

from __future__ import annotations

import networkx as nx
from ortools.sat.python import cp_model

from app.calendar_provider.schemas import CandidateSlot
from app.optimizer.models import Recommendation, ScheduleChange


def solve_classical(
    graph: nx.Graph,
    candidates: list[CandidateSlot],
) -> list[Recommendation]:
    """Solve the meeting scheduling problem using OR-Tools CP-SAT.

    This is a Maximum Weighted Independent Set problem:
    - Variables: one boolean per candidate slot
    - Constraint: conflicting candidates can't both be selected
    - Objective: maximize the number of meetings scheduled

    Returns recommendations sorted by quality.
    """
    nodes = sorted(graph.nodes())
    if not nodes:
        return []

    model = cp_model.CpModel()

    # Create boolean variables for each candidate
    x = {}
    for node in nodes:
        x[node] = model.new_bool_var(f"x_{node}")

    # Constraint: conflicting candidates can't both be selected
    for u, v in graph.edges():
        model.add(x[u] + x[v] <= 1)

    # Constraint: at most one slot per meeting
    meetings: dict[str, list[int]] = {}
    for node in nodes:
        if node < len(candidates):
            mid = candidates[node].meeting_id
            meetings.setdefault(mid, []).append(node)

    for mid, meeting_nodes in meetings.items():
        model.add(sum(x[n] for n in meeting_nodes) <= 1)

    # Objective: maximize meetings scheduled (each selected slot = 1 meeting)
    model.maximize(sum(x[n] for n in nodes))

    # Solve
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10.0
    status = solver.solve(model)

    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return []

    # Extract solution
    selected = [n for n in nodes if solver.value(x[n]) == 1]
    changes = []
    for node in selected:
        if node < len(candidates):
            c = candidates[node]
            changes.append(ScheduleChange(
                meeting_id=c.meeting_id,
                report_id=c.report_id,
                new_start=c.slot.start,
                new_end=c.slot.end,
            ))

    # Build bitstring for comparison
    bitstring = "".join("1" if n in selected else "0" for n in nodes)

    recommendations = [
        Recommendation(
            rank=1,
            changes=changes,
            confidence=1.0,  # CP-SAT gives exact solution
            bitstring=bitstring,
            sample_count=0,
            meetings_scheduled=len(changes),
            source="classical",
        )
    ]

    # Also try to find alternative solutions by excluding the first
    if selected:
        model2 = model.clone()
        # Exclude current solution
        model2.add(sum(x[n] for n in selected) <= len(selected) - 1)
        solver2 = cp_model.CpSolver()
        solver2.parameters.max_time_in_seconds = 5.0
        status2 = solver2.solve(model2)

        if status2 in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            selected2 = [n for n in nodes if solver2.value(x[n]) == 1]
            changes2 = []
            for node in selected2:
                if node < len(candidates):
                    c = candidates[node]
                    changes2.append(ScheduleChange(
                        meeting_id=c.meeting_id,
                        report_id=c.report_id,
                        new_start=c.slot.start,
                        new_end=c.slot.end,
                    ))
            if changes2:
                bitstring2 = "".join("1" if n in selected2 else "0" for n in nodes)
                recommendations.append(Recommendation(
                    rank=2,
                    changes=changes2,
                    confidence=1.0,
                    bitstring=bitstring2,
                    meetings_scheduled=len(changes2),
                    source="classical",
                ))

    return recommendations

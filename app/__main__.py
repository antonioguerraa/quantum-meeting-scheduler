"""CLI demo: run quantum vs classical meeting optimization.

Usage: python -m app
"""

from __future__ import annotations

import base64
from pathlib import Path
from zoneinfo import ZoneInfo

from app.calendar_provider.mock_provider import MockCalendarProvider
from app.optimizer.service import run_optimization


def _save_plot(b64_data: str, filename: str) -> None:
    path = Path(filename)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(base64.b64decode(b64_data))
    print(f"  Saved: {path}")


def main() -> None:
    print("=" * 70)
    print("  QUANTUM MEETING SCHEDULER — Pasqal/Pulser POC")
    print("=" * 70)
    print()

    # Set up mock calendar
    provider = MockCalendarProvider()
    team = {u.id: u for u in provider.get_team()}
    manager = provider.get_manager()

    # Show team
    print("TEAM (multi-timezone):")
    print(f"  Manager: {manager.name} — {manager.timezone}")
    for u in provider.get_team():
        if u.id != manager.id:
            print(f"  Report:  {u.name:10s} — {u.timezone}")
    print()

    # Show 1:1s
    one_on_ones = provider.get_one_on_ones()
    print("1:1 MEETINGS:")
    for m in one_on_ones:
        report = team[m.report_id]
        tz = ZoneInfo(report.timezone)
        status = "CONFLICTED" if m.is_conflicted else "OK"
        slot_str = ""
        if m.current_slot:
            local = m.current_slot.start.astimezone(tz)
            slot_str = f"{m.current_slot.start.strftime('%a %H:%M')} UTC / {local.strftime('%H:%M')} {report.timezone}"
        print(f"  [{status:10s}] {m.title:25s} — {slot_str}")
    print()

    # Run optimization
    print("Running quantum + classical optimization...")
    print()
    result = run_optimization(provider)

    # Results
    print(f"CONFLICT GRAPH: {result.n_nodes} nodes, {result.n_edges} edges")
    print(f"  Conflicted meetings: {result.n_conflicted_meetings}")
    print()

    if result.register_validation:
        v = result.register_validation
        print(f"REGISTER VALIDATION:")
        print(f"  Atoms: {v['n_atoms']}")
        print(f"  Conflicts within blockade:     {v['conflicts_within_blockade']}")
        print(f"  Conflicts outside blockade:    {v['conflicts_outside_blockade']}")
        print(f"  Non-conflicts within blockade: {v['non_conflicts_within_blockade']}")
        print(f"  Non-conflicts outside blockade:{v['non_conflicts_outside_blockade']}")
        print()

    print(f"QUANTUM RESULTS (top 5, {result.quantum_time_ms:.0f}ms):")
    for rec in result.quantum_recommendations[:5]:
        print(f"  Rank {rec.rank}: {rec.meetings_scheduled} meetings, "
              f"confidence={rec.confidence:.3f}, "
              f"samples={rec.sample_count}, "
              f"bitstring={rec.bitstring}")
        for ch in rec.changes:
            report = team[ch.report_id]
            tz = ZoneInfo(report.timezone)
            local_start = ch.new_start.astimezone(tz)
            print(f"    → {ch.meeting_id}: {ch.new_start.strftime('%a %H:%M')} UTC "
                  f"({local_start.strftime('%H:%M')} {report.timezone})")
    print()

    print(f"CLASSICAL RESULTS ({result.classical_time_ms:.0f}ms):")
    for rec in result.classical_recommendations:
        print(f"  Rank {rec.rank}: {rec.meetings_scheduled} meetings, "
              f"bitstring={rec.bitstring}")
        for ch in rec.changes:
            report = team[ch.report_id]
            tz = ZoneInfo(report.timezone)
            local_start = ch.new_start.astimezone(tz)
            print(f"    → {ch.meeting_id}: {ch.new_start.strftime('%a %H:%M')} UTC "
                  f"({local_start.strftime('%H:%M')} {report.timezone})")
    print()

    # Save plots
    print("SAVING VISUALIZATIONS:")
    if result.conflict_graph_plot:
        _save_plot(result.conflict_graph_plot, "output/conflict_graph.png")
    if result.atom_register_plot:
        _save_plot(result.atom_register_plot, "output/atom_register.png")
    if result.pulse_sequence_plot:
        _save_plot(result.pulse_sequence_plot, "output/pulse_sequence.png")
    if result.results_histogram_plot:
        _save_plot(result.results_histogram_plot, "output/results_histogram.png")
    print()

    # Comparison
    print("=" * 70)
    print("COMPARISON: Quantum vs Classical")
    print("=" * 70)
    q_best = result.quantum_recommendations[0] if result.quantum_recommendations else None
    c_best = result.classical_recommendations[0] if result.classical_recommendations else None
    if q_best and c_best:
        print(f"  Quantum:   {q_best.meetings_scheduled} meetings scheduled "
              f"(confidence: {q_best.confidence:.3f}, time: {result.quantum_time_ms:.0f}ms)")
        print(f"  Classical: {c_best.meetings_scheduled} meetings scheduled "
              f"(exact solution, time: {result.classical_time_ms:.0f}ms)")
        if q_best.meetings_scheduled == c_best.meetings_scheduled:
            print("  → Both found optimal solution!")
        else:
            print(f"  → Quantum found {q_best.meetings_scheduled}/{c_best.meetings_scheduled} meetings")
    print()
    print("Done! Check output/ for visualization PNGs.")


if __name__ == "__main__":
    main()

"""Generate presentation-ready quantum visualization plots."""

from __future__ import annotations

import io
import base64
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import networkx as nx
import numpy as np

from pulser import Register, Sequence
from app.quantum.device import DEVICE

from app.calendar_provider.schemas import CandidateSlot


OUTPUT_DIR = Path("static/quantum_plots")


def ensure_output_dir() -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    return OUTPUT_DIR


def _fig_to_base64(fig: plt.Figure) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight",
                facecolor="white", edgecolor="none")
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("utf-8")


def plot_conflict_graph(
    graph: nx.Graph,
    candidates: list[CandidateSlot],
    solution_nodes: list[int] | None = None,
) -> str:
    """Plot the conflict graph with meeting nodes colored by meeting ID.

    Returns base64-encoded PNG.
    """
    fig, ax = plt.subplots(1, 1, figsize=(10, 8))

    # Color by meeting ID
    meeting_ids = list({candidates[n].meeting_id for n in sorted(graph.nodes()) if n < len(candidates)})
    cmap = plt.cm.Set2
    color_map = {mid: cmap(i / max(len(meeting_ids), 1)) for i, mid in enumerate(meeting_ids)}

    nodes = sorted(graph.nodes())
    node_colors = []
    for n in nodes:
        if n < len(candidates):
            node_colors.append(color_map.get(candidates[n].meeting_id, "lightgray"))
        else:
            node_colors.append("lightgray")

    # Highlight solution
    if solution_nodes:
        edge_colors = ["gold" if n in solution_nodes else "black" for n in nodes]
        linewidths = [3 if n in solution_nodes else 1 for n in nodes]
    else:
        edge_colors = "black"
        linewidths = 1

    pos = nx.spring_layout(graph, seed=42, k=2)

    # Draw edges
    nx.draw_networkx_edges(graph, pos, ax=ax, alpha=0.3, edge_color="gray")

    # Draw nodes
    nx.draw_networkx_nodes(
        graph, pos, ax=ax,
        node_color=node_colors,
        edgecolors=edge_colors,
        linewidths=linewidths,
        node_size=500,
    )

    # Labels
    labels = {}
    for n in nodes:
        if n < len(candidates):
            c = candidates[n]
            labels[n] = f"{c.report_id}\n{c.slot.start.strftime('%a %H:%M')}"
        else:
            labels[n] = str(n)

    nx.draw_networkx_labels(graph, pos, labels, ax=ax, font_size=7)

    # Legend
    patches = [mpatches.Patch(color=color_map[mid], label=mid) for mid in meeting_ids]
    ax.legend(handles=patches, loc="upper left", fontsize=8)

    ax.set_title("Meeting Conflict Graph\n(edges = conflicts, colors = meetings)", fontsize=12)
    ax.axis("off")

    return _fig_to_base64(fig)


def plot_atom_register(register: Register) -> str:
    """Plot the 2D atom register layout with blockade radius circles.

    Returns base64-encoded PNG.
    """
    fig, ax = plt.subplots(1, 1, figsize=(10, 8))

    coords = {name: np.array(pos) for name, pos in register.qubits.items()}
    blockade_r = DEVICE.rydberg_blockade_radius(1.0)

    # Plot atoms
    for name, pos in coords.items():
        circle = plt.Circle(pos, blockade_r / 2, fill=False,
                          color="red", alpha=0.2, linestyle="--")
        ax.add_patch(circle)
        ax.plot(pos[0], pos[1], "o", markersize=10, color="royalblue")
        ax.annotate(name, pos, textcoords="offset points",
                   xytext=(5, 5), fontsize=8)

    ax.set_aspect("equal")
    ax.set_title(f"Atom Register Layout\n({len(coords)} atoms, blockade radius = {blockade_r:.1f} µm)",
                fontsize=12)
    ax.set_xlabel("x (µm)")
    ax.set_ylabel("y (µm)")
    ax.grid(True, alpha=0.3)

    return _fig_to_base64(fig)


def plot_pulse_sequence(sequence: Sequence) -> str:
    """Plot the pulse sequence waveforms.

    Returns base64-encoded PNG.
    """
    fig, axes = plt.subplots(2, 1, figsize=(12, 6), sharex=True)

    # Use Pulser's built-in drawing
    # We'll extract the data and make our own pretty plot
    try:
        # Try to use Pulser's draw method to a figure
        fig2 = sequence.draw(draw_phase_area=False, show=False)
        plt.close(fig2)
    except Exception:
        pass

    # Manual plot of the global channel
    ch_name = list(sequence.declared_channels.keys())[0]
    ch_schedule = sequence._schedule[ch_name]

    times = []
    omegas = []
    deltas = []

    t = 0
    for slot in ch_schedule:
        if slot.type == "target":
            continue
        pulse = slot.type
        if hasattr(pulse, "amplitude") and hasattr(pulse, "detuning"):
            duration = pulse.duration
            ts = np.linspace(0, duration - 1, min(duration, 200))
            for ti in ts:
                times.append(t + ti)
                omegas.append(pulse.amplitude.samples[min(int(ti), len(pulse.amplitude.samples) - 1)])
                deltas.append(pulse.detuning.samples[min(int(ti), len(pulse.detuning.samples) - 1)])
            t += duration

    if times:
        times_us = np.array(times) / 1000  # ns → µs

        axes[0].plot(times_us, omegas, color="royalblue", linewidth=2)
        axes[0].fill_between(times_us, omegas, alpha=0.2, color="royalblue")
        axes[0].set_ylabel("Ω (rad/µs)", fontsize=11)
        axes[0].set_title("Pulse Sequence", fontsize=12)
        axes[0].grid(True, alpha=0.3)

        axes[1].plot(times_us, deltas, color="coral", linewidth=2)
        axes[1].fill_between(times_us, deltas, alpha=0.2, color="coral")
        axes[1].set_ylabel("δ (rad/µs)", fontsize=11)
        axes[1].set_xlabel("Time (µs)", fontsize=11)
        axes[1].grid(True, alpha=0.3)
    else:
        axes[0].text(0.5, 0.5, "No pulse data available", transform=axes[0].transAxes,
                    ha="center", fontsize=12)
        axes[1].text(0.5, 0.5, "No pulse data available", transform=axes[1].transAxes,
                    ha="center", fontsize=12)

    fig.tight_layout()
    return _fig_to_base64(fig)


def plot_results_histogram(
    counts: Counter,
    graph: nx.Graph,
    candidates: list[CandidateSlot],
    top_n: int = 15,
) -> str:
    """Plot a histogram of measurement results.

    Returns base64-encoded PNG.
    """
    fig, ax = plt.subplots(1, 1, figsize=(12, 6))

    # Get top bitstrings
    most_common = counts.most_common(top_n)
    if not most_common:
        ax.text(0.5, 0.5, "No results", transform=ax.transAxes,
               ha="center", fontsize=14)
        return _fig_to_base64(fig)

    bitstrings = [bs for bs, _ in most_common]
    freqs = [c for _, c in most_common]

    # Color valid independent sets green, invalid red
    nodes = sorted(graph.nodes())
    colors = []
    for bs in bitstrings:
        selected = [nodes[i] for i, b in enumerate(bs) if b == "1"]
        is_valid = True
        for i, n1 in enumerate(selected):
            for n2 in selected[i + 1:]:
                if graph.has_edge(n1, n2):
                    is_valid = False
                    break
            if not is_valid:
                break
        colors.append("seagreen" if is_valid else "lightcoral")

    bars = ax.bar(range(len(bitstrings)), freqs, color=colors)

    # Labels: show bitstring and decoded meetings
    x_labels = []
    for bs in bitstrings:
        selected = [nodes[i] for i, b in enumerate(bs) if b == "1" and i < len(candidates)]
        meeting_names = []
        for n in selected:
            if n < len(candidates):
                c = candidates[n]
                meeting_names.append(f"{c.report_id}")
        label = bs + "\n" + ",".join(meeting_names) if meeting_names else bs
        x_labels.append(label)

    ax.set_xticks(range(len(bitstrings)))
    ax.set_xticklabels(x_labels, rotation=45, ha="right", fontsize=7)
    ax.set_ylabel("Sample Count", fontsize=11)
    ax.set_title("Quantum Measurement Results\n(green = valid schedule, red = conflict)",
                fontsize=12)

    # Legend
    green_patch = mpatches.Patch(color="seagreen", label="Valid (Independent Set)")
    red_patch = mpatches.Patch(color="lightcoral", label="Invalid (has conflicts)")
    ax.legend(handles=[green_patch, red_patch], fontsize=9)

    fig.tight_layout()
    return _fig_to_base64(fig)

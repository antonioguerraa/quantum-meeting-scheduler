"""Map a conflict graph to a Pulser atom Register.

Atoms are positioned so that:
- Connected nodes (conflicts) are within the Rydberg blockade radius
- Disconnected nodes are beyond the blockade radius

This makes the Maximum Independent Set the native ground state.
"""

from __future__ import annotations

import numpy as np
import networkx as nx
from scipy.optimize import minimize
from scipy.spatial.distance import pdist, squareform

from pulser import Register
from app.quantum.device import DEVICE


# Blockade radius for the device (in µm)
BLOCKADE_RADIUS = DEVICE.rydberg_blockade_radius(1.0)

# Atoms within this distance are "conflicting"
CONFLICT_DISTANCE = 0.7 * BLOCKADE_RADIUS  # Well within blockade
# Atoms beyond this distance are "compatible"
SAFE_DISTANCE = 1.5 * BLOCKADE_RADIUS  # Well outside blockade


def _layout_cost(
    flat_coords: np.ndarray,
    adjacency: np.ndarray,
    n_nodes: int,
) -> float:
    """Cost function for atom placement optimization.

    Minimizes the difference between desired and actual distances:
    - Connected nodes should be at CONFLICT_DISTANCE
    - Disconnected nodes should be at SAFE_DISTANCE
    """
    coords = flat_coords.reshape(n_nodes, 2)
    dist_matrix = squareform(pdist(coords))

    cost = 0.0
    for i in range(n_nodes):
        for j in range(i + 1, n_nodes):
            actual = dist_matrix[i, j]
            if adjacency[i, j]:
                # Should be close (within blockade)
                target = CONFLICT_DISTANCE
                cost += (actual - target) ** 2 * 10.0  # Higher weight for conflicts
            else:
                # Should be far (outside blockade)
                target = SAFE_DISTANCE
                if actual < target:
                    cost += (target - actual) ** 2 * 5.0

    return cost


def graph_to_register(graph: nx.Graph) -> Register:
    """Convert a conflict graph to a Pulser atom Register.

    Uses optimization to find 2D positions where:
    - Conflicting atoms are within the Rydberg blockade radius
    - Non-conflicting atoms are outside the blockade radius
    """
    n = graph.number_of_nodes()
    if n == 0:
        raise ValueError("Empty graph — no candidate slots to schedule")

    nodes = sorted(graph.nodes())
    adjacency = nx.adjacency_matrix(graph, nodelist=nodes).toarray()

    # Initial layout: use spring layout as starting point, scaled
    pos_init = nx.spring_layout(graph, seed=42, scale=SAFE_DISTANCE)
    x0 = np.array([pos_init[node] for node in nodes]).flatten()

    # Optimize positions
    result = minimize(
        _layout_cost,
        x0,
        args=(adjacency, n),
        method="L-BFGS-B",
        options={"maxiter": 2000, "ftol": 1e-10},
    )

    coords = result.x.reshape(n, 2)

    # Snap to device constraints: minimum inter-atom distance
    min_device_dist = DEVICE.min_atom_distance
    dist_matrix = squareform(pdist(coords))
    np.fill_diagonal(dist_matrix, np.inf)

    # Scale up if any atoms are too close
    min_actual = dist_matrix.min()
    if min_actual < min_device_dist:
        scale_factor = (min_device_dist + 0.5) / min_actual
        coords *= scale_factor

    # Build register with atom labels
    atom_dict = {}
    for idx, node in enumerate(nodes):
        label = graph.nodes[node].get("label", f"q{node}")
        # Pulser requires short labels
        atom_dict[f"q{node}"] = (coords[idx, 0], coords[idx, 1])

    return Register(atom_dict)


def validate_register(graph: nx.Graph, register: Register) -> dict:
    """Validate that the register correctly encodes the conflict graph.

    Returns a dict with validation metrics.
    """
    nodes = sorted(graph.nodes())
    coords = np.array([register.qubits[f"q{n}"] for n in nodes])
    dist_matrix = squareform(pdist(coords))

    blockade_r = BLOCKADE_RADIUS
    results = {
        "n_atoms": len(nodes),
        "n_edges": graph.number_of_edges(),
        "blockade_radius": blockade_r,
        "conflicts_within_blockade": 0,
        "conflicts_outside_blockade": 0,
        "non_conflicts_within_blockade": 0,
        "non_conflicts_outside_blockade": 0,
    }

    adjacency = nx.adjacency_matrix(graph, nodelist=nodes).toarray()
    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            within = dist_matrix[i, j] <= blockade_r
            is_edge = bool(adjacency[i, j])
            if is_edge and within:
                results["conflicts_within_blockade"] += 1
            elif is_edge and not within:
                results["conflicts_outside_blockade"] += 1
            elif not is_edge and within:
                results["non_conflicts_within_blockade"] += 1
            else:
                results["non_conflicts_outside_blockade"] += 1

    return results

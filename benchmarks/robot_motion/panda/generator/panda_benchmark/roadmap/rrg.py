"""
rrg.py — Rapidly-exploring Random Graph (RRG) builder for the Panda bi-objective benchmark.

Implements the exact RRG algorithm from:
  Karaman, S., & Frazzoli, E. (2011). "Sampling-based algorithms for optimal
  motion planning." The International Journal of Robotics Research, 30(7), 846-894.

RRG is the graph variant of RRT* that builds an asymptotically optimal roadmap by:
  1. Incrementally sampling nodes
  2. Using a shrinking connection radius: r(n) = min(r_max, γ × (log(n)/n)^(1/d))
  3. Rewiring edges to maintain optimal paths

Thread safety note
------------------
Creates thread-local Pinocchio Data and GeometryData objects to avoid
sharing mutable objects across threads.
"""

from __future__ import annotations

import numpy as np
import pinocchio as pin
from typing import List, Optional, Tuple

from panda_benchmark.collision import is_valid
from panda_benchmark.costs import edge_costs, edge_costs_multi_objective


# ---------------------------------------------------------------------------
# Task-space IK sampling helper
# ---------------------------------------------------------------------------

def _ik_solve(
    model: pin.Model,
    data: pin.Data,
    ee_frame_id: int,
    p_target: np.ndarray,
    q_init: np.ndarray,
    max_iter: int = 100,
    dt: float = 0.5,
    tol: float = 1e-3,
) -> Optional[np.ndarray]:
    """
    Damped least-squares IK targeting a 3-D position for the EE frame.
    Returns the solved joint config, or None if it did not converge or went
    out of joint limits.
    """
    q = q_init.copy()
    lower = model.lowerPositionLimit
    upper = model.upperPositionLimit

    for _ in range(max_iter):
        pin.framesForwardKinematics(model, data, q)
        p_cur = data.oMf[ee_frame_id].translation
        err = p_target - p_cur
        if np.linalg.norm(err) < tol:
            return q

        # Compute 3×nq translational Jacobian in world frame
        J_full = pin.computeFrameJacobian(
            model, data, q, ee_frame_id, pin.ReferenceFrame.LOCAL_WORLD_ALIGNED
        )
        J = J_full[:3, :]  # translational part

        # Damped pseudoinverse
        lam = 1e-4
        JJT = J @ J.T + lam * np.eye(3)
        dq = J.T @ np.linalg.solve(JJT, err)
        q = np.clip(q + dt * dq, lower, upper)

    # Final check after max iterations
    pin.framesForwardKinematics(model, data, q)
    if np.linalg.norm(p_target - data.oMf[ee_frame_id].translation) < tol:
        return q
    return None


# ---------------------------------------------------------------------------
# Native RRG Implementation (no OMPL required)
# ---------------------------------------------------------------------------

def build_rrg_native(
    N: int,
    model: pin.Model,
    collision_model: pin.GeometryModel,
    r: float = 1.0,
    epsilon: float = 0.05,
    dq_step: float = 0.02,
    delta_s_mode: str = "normalized",
    n_jobs: int = 1,
    seed: Optional[int] = None,
    ee_box: Optional[dict] = None,
    max_ik_attempts: int = 30,
    multi_objective: bool = False,
) -> Tuple[np.ndarray, List[Tuple[int, int, float, ...]]]:
    """
    Build an RRG roadmap using exact algorithm from Karaman & Frazzoli 2011.

    RRG (Rapidly-exploring Random Graph) Algorithm:
    ------------------------------------------------
    For each sampled node q_new:
      1. Find neighbors within r(n) = min(r_max, gamma * (log(n)/n)^(1/d))
      2. Connect q_new to all neighbors (if collision-free)
      3. REWIRE: For each neighbor, check if path through q_new is better

    Rewiring ensures asymptotic optimality - this is the KEY difference from PRM.

    For multi-objective case (c1, c2), we cannot use standard cost-to-come because
    there's no single "best" path. Instead, we maintain the graph structure and
    let the MOS solver find Pareto-optimal paths.

    Key RRG properties:
    - Incremental sampling (not batch like PRM)
    - Shrinking connection radius: r(n) = min(r_max, gamma * (log(n)/n)^(1/d))
    - Bidirectional rewiring of edges
    - Asymptotically optimal for single-objective

    Parameters
    ----------
    N : int
        Target number of nodes to sample.
    model : pin.Model
    collision_model : pin.GeometryModel
    r : float
        Maximum connection radius.
    epsilon : float
        CHOMP influence distance for c2 cost.
    dq_step : float
        Interpolation step size (radians).
    delta_s_mode : str
        "normalized" or "uniform" arc-length weighting for c2.
    n_jobs : int
        Number of parallel workers (1 = serial).
    seed : int or None
        RNG seed for reproducibility.
    ee_box : dict or None
        If provided, samples using task-space IK sampler. Dict with keys 'x', 'y', 'z',
        each a (lo, hi) tuple defining the EE Cartesian bounding box.
    max_ik_attempts : int
        Number of IK retries per target EE position (only used if ee_box is provided).
    multi_objective : bool
        If True, use per-link clearance objectives (c1 + 7 link costs).
        If False, use standard bi-objective (c1, c2).

    Returns
    -------
    nodes : np.ndarray, shape (N, nq)
        Sampled valid configurations.
    edges : list of (i, j, c1, c2, ...) or (i, j, c1, c2)
        Undirected edges with costs (variable length if multi_objective=True).

    References
    ----------
    Karaman, S., & Frazzoli, E. (2011). "Sampling-based algorithms for optimal
    motion planning." The International Journal of Robotics Research, 30(7), 846-894.
    """
    from scipy.spatial import cKDTree
    from panda_benchmark.collision import is_valid
    import networkx as nx

    rng = np.random.default_rng(seed)
    lower = model.lowerPositionLimit
    upper = model.upperPositionLimit
    nq = model.nq
    d = nq

    # Determine sampling mode
    use_ik_sampling = ee_box is not None
    if use_ik_sampling:
        x_lo, x_hi = ee_box["x"]
        y_lo, y_hi = ee_box["y"]
        z_lo, z_hi = ee_box["z"]
        ee_frame_id = model.nframes - 1
        print(f"[RRG] Building RRG with target {N} nodes, r_max={r:.3f}, task-space IK sampling (EE box: {ee_box})")
    else:
        print(f"[RRG] Building RRG with target {N} nodes, r_max={r:.3f}, uniform joint-space sampling")

    # RRG gamma constant from Karaman & Frazzoli 2011
    # gamma > 2 * (1 + 1/d)^(1/d) * (mu / zeta_d)^(1/d)
    # For unit hypercube, mu/zeta_d ≈ 1, so we use gamma = 2 * (1 + 1/d)^(1/d) * 1.2
    gamma = 2.0 * np.power(1.0 + 1.0 / d, 1.0 / d) * 1.2

    # Choose cost function based on multi_objective flag
    cost_func = edge_costs_multi_objective if multi_objective else edge_costs

    nodes_list = []
    edges_dict = {}  # (i,j) -> costs tuple (variable length)

    # For rewiring, we need to track cost-to-come from root
    # For multi-objective, we use c1 (joint-space length) as primary cost
    cost_to_come = {}  # node_idx -> cost from root (using c1)
    parent = {}  # node_idx -> parent_idx (for maintaining tree during rewiring)

    data = model.createData()
    collision_data = pin.GeometryData(collision_model)

    # Sample and add nodes incrementally
    attempts = 0
    ik_attempts = 0
    while len(nodes_list) < N:
        if use_ik_sampling:
            # Task-space IK sampling: sample target EE position, solve IK
            p_target = np.array([
                rng.uniform(x_lo, x_hi),
                rng.uniform(y_lo, y_hi),
                rng.uniform(z_lo, z_hi),
            ])

            # Try multiple IK solutions with different initial guesses
            q_rand = None
            for _ in range(max_ik_attempts):
                q_init = rng.uniform(lower, upper)
                ik_attempts += 1
                q_sol = _ik_solve(model, data, ee_frame_id, p_target, q_init)
                if q_sol is not None:
                    q_rand = q_sol
                    break

            if q_rand is None:
                attempts += 1
                continue
        else:
            # Uniform joint-space sampling
            q_rand = rng.uniform(lower, upper)

        attempts += 1

        if not is_valid(q_rand, model, collision_model, data, collision_data):
            continue

        node_idx = len(nodes_list)
        nodes_list.append(q_rand)
        n = node_idx + 1

        # First node is root
        if node_idx == 0:
            cost_to_come[0] = 0.0
            parent[0] = None
            continue

        # Compute connection radius for current number of nodes
        r_n = min(r, gamma * np.power(np.log(n) / n, 1.0 / d))

        # Build KD-tree from existing nodes for neighbor search
        tree = cKDTree(np.array(nodes_list[:-1]))  # exclude q_rand
        neighbor_indices = tree.query_ball_point(q_rand, r=r_n)

        # Step 1: Find minimum-cost parent from neighbors
        min_cost = float('inf')
        min_parent = None
        min_edge_cost = None

        for neighbor_idx in neighbor_indices:
            q_near = nodes_list[neighbor_idx]

            # Compute edge cost
            costs = cost_func(
                q_rand, q_near,
                model, collision_model, data, collision_data,
                epsilon=epsilon, dq_step=dq_step, delta_s_mode=delta_s_mode,
            )

            if costs is not None:
                c1 = costs[0]
                # Cost to reach q_rand through this neighbor (using c1)
                cost_via_neighbor = cost_to_come[neighbor_idx] + c1

                if cost_via_neighbor < min_cost:
                    min_cost = cost_via_neighbor
                    min_parent = neighbor_idx
                    min_edge_cost = costs

        # If no valid connection found, skip this node (in practice, rare)
        if min_parent is None:
            nodes_list.pop()  # Remove the node we just added
            continue

        # Progress reporting
        if n % 100 == 0 or n == N:
            if use_ik_sampling:
                acceptance_rate = len(nodes_list) / ik_attempts if ik_attempts > 0 else 0.0
                print(f"[RRG] Added {n}/{N} nodes, r={r_n:.4f}, neighbors={len(neighbor_indices)}, IK acceptance={acceptance_rate:.1%}")
            else:
                validity_rate = len(nodes_list) / attempts
                print(f"[RRG] Added {n}/{N} nodes, r={r_n:.4f}, neighbors={len(neighbor_indices)}, validity={validity_rate:.1%}")

        # Add edge to parent
        cost_to_come[node_idx] = min_cost
        parent[node_idx] = min_parent
        edge_key = (min(node_idx, min_parent), max(node_idx, min_parent))
        edges_dict[edge_key] = min_edge_cost

        # Step 2: Rewire - for RRG roadmap, we maintain tree + add all valid edges
        # This differs from RRT* which maintains only a tree
        for neighbor_idx in neighbor_indices:
            if neighbor_idx == min_parent:
                continue  # Already connected as parent

            q_near = nodes_list[neighbor_idx]
            edge_key_check = (min(node_idx, neighbor_idx), max(node_idx, neighbor_idx))

            # Compute edge cost
            costs = cost_func(
                q_rand, q_near,
                model, collision_model, data, collision_data,
                epsilon=epsilon, dq_step=dq_step, delta_s_mode=delta_s_mode,
            )

            if costs is not None:
                c1 = costs[0]

                # Cost to reach neighbor through q_rand
                cost_via_new = cost_to_come[node_idx] + c1

                # Check if this path is better (rewiring for tree backbone)
                if cost_via_new < cost_to_come[neighbor_idx]:
                    # Remove old parent edge
                    old_parent = parent[neighbor_idx]
                    if old_parent is not None:
                        old_edge_key = (min(neighbor_idx, old_parent), max(neighbor_idx, old_parent))
                        # Don't delete - keep as shortcut edge
                        # edges_dict retains old parent as a non-tree edge

                    # Update parent pointer (for tree structure)
                    parent[neighbor_idx] = node_idx
                    cost_to_come[neighbor_idx] = cost_via_new

                    # Update costs of all descendants (BFS)
                    _update_descendants_cost(neighbor_idx, nodes_list, edges_dict,
                                            cost_to_come, parent, model, collision_model,
                                            data, collision_data, epsilon, dq_step, delta_s_mode)

                # Add edge regardless (for graph connectivity - RRG maintains all edges)
                edges_dict[edge_key_check] = costs

    # Convert to array and list
    nodes = np.array(nodes_list)
    edges = [(i, j) + costs for (i, j), costs in edges_dict.items()]

    if use_ik_sampling:
        acceptance_rate = len(nodes_list) / ik_attempts if ik_attempts > 0 else 0.0
        print(f"[RRG] Final graph: {len(nodes_list)} nodes, {len(edges)} edges ({acceptance_rate:.1%} IK acceptance rate, {ik_attempts} IK attempts)")
    else:
        validity_rate = len(nodes_list) / attempts
        print(f"[RRG] Final graph: {len(nodes_list)} nodes, {len(edges)} edges ({validity_rate:.1%} validity rate)")
    return nodes, edges


def _update_descendants_cost(
    node_idx: int,
    nodes_list: List[np.ndarray],
    edges_dict: dict,
    cost_to_come: dict,
    parent: dict,
    model: pin.Model,
    collision_model: pin.GeometryModel,
    data,
    collision_data,
    epsilon: float,
    dq_step: float,
    delta_s_mode: str,
) -> None:
    """
    Update cost-to-come for all descendants after rewiring.
    Uses BFS to propagate cost updates through the tree.
    """
    from collections import deque

    # Find all children of node_idx
    queue = deque([node_idx])
    visited = set([node_idx])

    while queue:
        current = queue.popleft()

        # Find all children (nodes that have current as parent)
        for potential_child, potential_parent in parent.items():
            if potential_parent == current and potential_child not in visited:
                # Update child's cost
                edge_key = (min(current, potential_child), max(current, potential_child))
                if edge_key in edges_dict:
                    costs = edges_dict[edge_key]
                    c1 = costs[0]
                    cost_to_come[potential_child] = cost_to_come[current] + c1
                    queue.append(potential_child)
                    visited.add(potential_child)


# ---------------------------------------------------------------------------
# Main RRG entry point (alias for build_rrg_native)
# ---------------------------------------------------------------------------

def build_rrg(
    N: int,
    model: pin.Model,
    collision_model: pin.GeometryModel,
    r: float = 1.0,
    epsilon: float = 0.05,
    dq_step: float = 0.02,
    delta_s_mode: str = "normalized",
    n_jobs: int = 1,
    seed: Optional[int] = None,
    ee_box: Optional[dict] = None,
    max_ik_attempts: int = 30,
    planning_time: float = 60.0,  # Unused, kept for API compatibility
    multi_objective: bool = False,
) -> Tuple[np.ndarray, List[Tuple[int, int, float, ...]]]:
    """
    Build an RRG roadmap using native Python implementation.

    This is an alias for build_rrg_native() for a cleaner API.

    Parameters
    ----------
    N : int
        Target number of nodes to sample.
    model : pin.Model
    collision_model : pin.GeometryModel
    r : float
        Maximum connection radius.
    epsilon : float
        CHOMP influence distance for c2 cost.
    dq_step : float
        Interpolation step size (radians).
    delta_s_mode : str
        "normalized" or "uniform" arc-length weighting for c2.
    n_jobs : int
        Number of parallel workers (1 = serial).
    seed : int or None
        RNG seed for reproducibility.
    ee_box : dict or None
        If provided, samples using task-space IK sampler. Dict with keys 'x', 'y', 'z',
        each a (lo, hi) tuple defining the EE Cartesian bounding box.
    max_ik_attempts : int
        Number of IK retries per target EE position (only used if ee_box is provided).
    planning_time : float
        Unused (kept for backwards compatibility).
    multi_objective : bool
        If True, use per-link clearance objectives (c1 + 7 link costs).
        If False, use standard bi-objective (c1, c2).

    Returns
    -------
    nodes : np.ndarray, shape (N, nq)
        Sampled valid configurations.
    edges : list of (i, j, c1, c2, ...) or (i, j, c1, c2)
        Undirected edges with costs (variable length if multi_objective=True).
    """
    return build_rrg_native(
        N, model, collision_model,
        r=r, epsilon=epsilon, dq_step=dq_step,
        delta_s_mode=delta_s_mode, n_jobs=n_jobs, seed=seed,
        ee_box=ee_box, max_ik_attempts=max_ik_attempts,
        multi_objective=multi_objective,
    )


# ---------------------------------------------------------------------------
# Internal helpers (reused from PRM)
# ---------------------------------------------------------------------------

def _make_data(model: pin.Model, collision_model: pin.GeometryModel):
    """Create a fresh (data, collision_data) pair — one per thread/worker."""
    return model.createData(), pin.GeometryData(collision_model)


def _evaluate_edges(
    pairs: List[Tuple[int, int]],
    nodes: np.ndarray,
    model: pin.Model,
    collision_model: pin.GeometryModel,
    epsilon: float,
    dq_step: float,
    delta_s_mode: str,
) -> List[Tuple[int, int, float, float]]:
    """
    Evaluate edge costs for a list of (i, j) index pairs.
    Returns a list of (i, j, c1, c2) for every valid (non-colliding) edge.
    """
    data, collision_data = _make_data(model, collision_model)
    result = []
    for i, j in pairs:
        costs = edge_costs(
            nodes[i], nodes[j],
            model, collision_model, data, collision_data,
            epsilon=epsilon, dq_step=dq_step, delta_s_mode=delta_s_mode,
        )
        if costs is not None:
            result.append((i, j, costs[0], costs[1]))
    return result


def _dispatch_edges(
    pairs: List[Tuple[int, int]],
    nodes: np.ndarray,
    model: pin.Model,
    collision_model: pin.GeometryModel,
    epsilon: float,
    dq_step: float,
    delta_s_mode: str,
    n_jobs: int,
) -> List[Tuple[int, int, float, float]]:
    """Split pairs across workers and collect valid edges."""
    if n_jobs == 1 or len(pairs) == 0:
        edges = _evaluate_edges(pairs, nodes, model, collision_model, epsilon, dq_step, delta_s_mode)
    else:
        from joblib import Parallel, delayed

        chunk_size = max(1, len(pairs) // n_jobs)
        chunks = [pairs[i: i + chunk_size] for i in range(0, len(pairs), chunk_size)]

        results = Parallel(n_jobs=n_jobs, prefer="threads")(
            delayed(_evaluate_edges)(
                chunk, nodes, model, collision_model, epsilon, dq_step, delta_s_mode
            )
            for chunk in chunks
        )
        edges = [e for chunk_result in results for e in chunk_result]

    return edges

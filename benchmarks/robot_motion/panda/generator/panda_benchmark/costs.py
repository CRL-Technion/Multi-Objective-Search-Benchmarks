"""
costs.py — Bi-objective edge cost functions for the Panda PRM benchmark.

Objectives
----------
c1 : joint-space path length (sum of L2 distances between consecutive waypoints)
c2 : CHOMP-style clearance cost (sum of U(d_k) * ||dq_k|| over waypoints)

Both are minimization objectives.
"""

import numpy as np
from typing import Optional, Tuple

import pinocchio as pin

from panda_benchmark.interpolate import interpolate
from panda_benchmark.collision import clearance


def joint_length(waypoints: list) -> float:
    """
    Compute the joint-space path length: sum of L2 distances between
    consecutive waypoints.

    Parameters
    ----------
    waypoints : list of np.ndarray, shape (nq,)

    Returns
    -------
    float  >= 0
    """
    total = 0.0
    for k in range(len(waypoints) - 1):
        total += float(np.linalg.norm(waypoints[k + 1] - waypoints[k]))
    return total


def chomp_potential(d: float, epsilon: float) -> float:
    """
    CHOMP obstacle potential U(d):
        0                    if d >= epsilon
        (d - epsilon)^2      if 0 < d < epsilon
           / (2 * epsilon)
        -d + epsilon/2       if d <= 0  (defensive fallback; in practice
                                          edges with d<=0 are rejected)

    Parameters
    ----------
    d : float
        Signed minimum distance to the nearest obstacle/self-collision.
    epsilon : float
        Influence distance (> 0).

    Returns
    -------
    float  >= 0
    """
    if d >= epsilon:
        return 0.0
    elif d > 0.0:
        return (d - epsilon) ** 2 / (2.0 * epsilon)
    else:
        # Defensive fallback: linear extension beyond contact.
        # Should never be reached because edge_costs() rejects d <= 0.
        return -d + epsilon / 2.0


def edge_costs(
    q1: np.ndarray,
    q2: np.ndarray,
    model: pin.Model,
    collision_model: pin.GeometryModel,
    data: pin.Data,
    collision_data: pin.GeometryData,
    epsilon: float = 0.05,
    dq_step: float = 0.02,
    delta_s_mode: str = "normalized",
) -> Optional[Tuple[float, float]]:
    """
    Compute bi-objective edge costs (c1, c2) for the straight-line segment
    from q1 to q2 in joint space.

    The edge is first interpolated into K+1 waypoints. For each waypoint q_k,
    we compute d_k = clearance(q_k). If any d_k <= 0, the edge is in collision
    and we return None. Otherwise:

        c1 = joint_length(waypoints)
        c2 = sum_k  U(d_k) * delta_s_k

    where delta_s_k is the local arc-length weight:
        "normalized" : delta_s_k = ||q_{k+1} - q_{k-1}|| / 2  (trapezoid)
                       for endpoints: ||q1 - q0|| / 2 and ||qK - q_{K-1}|| / 2
        "uniform"    : delta_s_k = 1  (unweighted sum of potentials)

    Parameters
    ----------
    q1, q2 : np.ndarray, shape (nq,)
    model, collision_model : pinocchio model objects
    data, collision_data : mutable pinocchio data objects (must be thread-local)
    epsilon : float
        CHOMP influence distance (metres).
    dq_step : float
        Maximum joint step size for interpolation (radians).
    delta_s_mode : str
        "normalized" or "uniform".

    Returns
    -------
    (c1, c2) : tuple of float, or None if edge is invalid.
    """
    waypoints = interpolate(q1, q2, dq_step)
    K = len(waypoints) - 1  # number of segments

    # Compute clearances for all waypoints in one pass
    distances = []
    for q_k in waypoints:
        d_k = clearance(q_k, model, collision_model, data, collision_data)
        if d_k <= 0.0:
            return None  # collision detected — reject edge
        distances.append(d_k)

    # c1: total joint-space path length
    c1 = 0.0
    for k in range(K):
        c1 += float(np.linalg.norm(waypoints[k + 1] - waypoints[k]))

    # c2: CHOMP clearance cost integrated along the path
    c2 = 0.0
    if delta_s_mode == "normalized":
        # Trapezoid quadrature weights: each interior point gets half the
        # step on each side; endpoints get only one half-step.
        seg_lengths = [
            float(np.linalg.norm(waypoints[k + 1] - waypoints[k]))
            for k in range(K)
        ]
        for k, d_k in enumerate(distances):
            left  = seg_lengths[k - 1] / 2.0 if k > 0 else 0.0
            right = seg_lengths[k]     / 2.0 if k < K else 0.0
            delta_s = left + right
            c2 += chomp_potential(d_k, epsilon) * delta_s
    else:
        # "uniform": simple unweighted sum
        for d_k in distances:
            c2 += chomp_potential(d_k, epsilon)

    return float(c1), float(c2)


def edge_costs_multi_objective(
    q1: np.ndarray,
    q2: np.ndarray,
    model: pin.Model,
    collision_model: pin.GeometryModel,
    data: pin.Data,
    collision_data: pin.GeometryData,
    epsilon: float = 0.05,
    dq_step: float = 0.02,
    delta_s_mode: str = "normalized",
) -> Optional[Tuple[float, ...]]:
    """
    Compute multi-objective edge costs (c1, c2, c3, ..., c_{nq+1}).

    The edge is first interpolated into K+1 waypoints. For each waypoint q_k,
    we compute clearances per link. If any link has clearance <= 0, the edge
    is in collision and we return None. Otherwise:

        c1 = joint_length(waypoints)
        c2 = integrated CHOMP potential for link 1
        c3 = integrated CHOMP potential for link 2
        ...
        c_{nq+1} = integrated CHOMP potential for link nq

    Each link's cost is computed by integrating U(d) along the path, where U(d)
    is the CHOMP potential function (same as standard c2). Lower CHOMP potential
    = safer (farther from obstacles).

    Parameters
    ----------
    q1, q2 : np.ndarray, shape (nq,)
    model, collision_model : pinocchio model objects
    data, collision_data : mutable pinocchio data objects (must be thread-local)
    epsilon : float
        CHOMP influence distance (metres).
    dq_step : float
        Maximum joint step size for interpolation (radians).
    delta_s_mode : str
        "normalized" or "uniform".

    Returns
    -------
    (c1, c2, ..., c_{nq+1}) : tuple of float, or None if edge is invalid.
        c1: joint-space path length
        c2-c_{nq+1}: integrated CHOMP potential for each moving link
    """
    from panda_benchmark.collision import clearance_per_link

    waypoints = interpolate(q1, q2, dq_step)
    K = len(waypoints) - 1  # number of segments

    # Compute per-link clearances for all waypoints
    nq = model.nq
    all_link_clearances = []
    for q_k in waypoints:
        link_clear = clearance_per_link(q_k, model, collision_model, data, collision_data)
        if np.any(link_clear <= 0.0):
            return None  # collision detected — reject edge
        all_link_clearances.append(link_clear)

    # c1: total joint-space path length
    c1 = 0.0
    for k in range(K):
        c1 += float(np.linalg.norm(waypoints[k + 1] - waypoints[k]))

    # c2-c_{nq+1}: CHOMP potential for each link
    # Compute the integrated CHOMP potential for each link along the path
    # This is analogous to c2 in the standard mode, but per-link instead of aggregated

    # Shape: (num_waypoints, nq)
    all_link_clearances = np.array(all_link_clearances)

    # For each link, integrate CHOMP potential along the path
    link_costs = []
    for link_idx in range(nq):
        link_potential = 0.0
        if delta_s_mode == "normalized":
            # Trapezoid quadrature weights
            seg_lengths = [
                float(np.linalg.norm(waypoints[k + 1] - waypoints[k]))
                for k in range(K)
            ]
            for k in range(len(waypoints)):
                d_k = all_link_clearances[k, link_idx]
                left = seg_lengths[k - 1] / 2.0 if k > 0 else 0.0
                right = seg_lengths[k] / 2.0 if k < K else 0.0
                delta_s = left + right
                link_potential += chomp_potential(d_k, epsilon) * delta_s
        else:
            # "uniform": simple unweighted sum
            for k in range(len(waypoints)):
                d_k = all_link_clearances[k, link_idx]
                link_potential += chomp_potential(d_k, epsilon)

        link_costs.append(float(link_potential))

    # Return as tuple: (c1, chomp_link1, chomp_link2, ..., chomp_link_nq)
    # All objectives are minimization (lower CHOMP potential = safer)
    costs = [float(c1)] + link_costs

    return tuple(costs)

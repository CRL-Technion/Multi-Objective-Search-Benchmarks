"""
collision.py — Clearance and validity queries for a configuration q.

All functions require pinocchio model/data/geometry objects that are
NOT shared across threads — callers must pass thread-local instances.
"""

import numpy as np
import pinocchio as pin


def clearance(
    q: np.ndarray,
    model: pin.Model,
    collision_model: pin.GeometryModel,
    data: pin.Data,
    collision_data: pin.GeometryData,
) -> float:
    """
    Return the signed minimum distance over all registered collision pairs at q.

    A positive value means the robot is collision-free (clearance = gap).
    A value <= 0 means at least one pair is penetrating or touching.

    Uses pin.computeDistances(), which runs FK + geometry update internally
    and populates collision_data.distanceResults with signed distances
    (negative = penetration) from HPP-FCL.

    Parameters
    ----------
    q : np.ndarray, shape (nq,)
    model, collision_model : pinocchio model objects
    data, collision_data : mutable pinocchio data objects (thread-local)

    Returns
    -------
    float
        min signed distance across all collision pairs.
    """
    pin.computeDistances(model, data, collision_model, collision_data, q)
    n_pairs = len(collision_model.collisionPairs)
    return float(
        min(
            collision_data.distanceResults[i].min_distance
            for i in range(n_pairs)
        )
    )


def clearance_per_link(
    q: np.ndarray,
    model: pin.Model,
    collision_model: pin.GeometryModel,
    data: pin.Data,
    collision_data: pin.GeometryData,
) -> np.ndarray:
    """
    Return minimum clearance for each moving robot link separately.

    For Panda 7-DOF, returns clearances for the 7 moving joints.
    Each value is the minimum signed distance from that link to any obstacle.

    Parameters
    ----------
    q : np.ndarray, shape (nq,)
    model, collision_model : pinocchio model objects
    data, collision_data : mutable pinocchio data objects (thread-local)

    Returns
    -------
    np.ndarray, shape (nq,)
        For each moving joint, the minimum signed distance to any obstacle.
        Positive = clearance, negative = penetration.
        Links with no nearby obstacles get a large positive value (10.0).
    """
    pin.computeDistances(model, data, collision_model, collision_data, q)

    nq = model.nq
    # Initialize clearances with large positive value (no obstacles nearby)
    link_clearances = np.full(nq, 10.0)

    # Iterate over all collision pairs
    for pair_idx in range(len(collision_model.collisionPairs)):
        pair = collision_model.collisionPairs[pair_idx]
        go1_idx = pair.first
        go2_idx = pair.second

        go1 = collision_model.geometryObjects[go1_idx]
        go2 = collision_model.geometryObjects[go2_idx]

        # Determine which is robot link and which is obstacle
        # parentJoint == 0 means world-fixed (obstacle)
        # parentJoint > 0 means attached to a robot joint

        link_joint_idx = None
        if go1.parentJoint > 0 and go2.parentJoint == 0:
            # go1 is robot, go2 is obstacle
            link_joint_idx = go1.parentJoint
        elif go2.parentJoint > 0 and go1.parentJoint == 0:
            # go2 is robot, go1 is obstacle
            link_joint_idx = go2.parentJoint
        else:
            # Both robot or both obstacles - skip
            continue

        # Convert joint index to array index (joints are 1-indexed in parentJoint)
        # For reduced Panda model, joint indices 1-7 correspond to the 7 DOF
        if 1 <= link_joint_idx <= nq:
            link_idx = link_joint_idx - 1
            dist = collision_data.distanceResults[pair_idx].min_distance
            link_clearances[link_idx] = min(link_clearances[link_idx], dist)

    return link_clearances


def is_valid(
    q: np.ndarray,
    model: pin.Model,
    collision_model: pin.GeometryModel,
    data: pin.Data,
    collision_data: pin.GeometryData,
) -> bool:
    """
    Return True iff q is within joint limits AND collision-free.

    Parameters
    ----------
    q : np.ndarray, shape (nq,)
    model, collision_model : pinocchio model objects
    data, collision_data : mutable pinocchio data objects (thread-local)

    Returns
    -------
    bool
    """
    lower = model.lowerPositionLimit
    upper = model.upperPositionLimit
    if not np.all((lower <= q) & (q <= upper)):
        return False
    return clearance(q, model, collision_model, data, collision_data) > 0

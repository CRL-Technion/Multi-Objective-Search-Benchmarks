"""
interpolate.py — Linear interpolation in joint space between two configurations.
"""

import numpy as np
from math import ceil


def interpolate(
    q1: np.ndarray,
    q2: np.ndarray,
    dq_step: float = 0.02,
) -> list:
    """
    Linearly interpolate between q1 and q2 in joint space.

    The step count K is chosen so that the largest joint displacement
    between consecutive waypoints is at most dq_step (radians).

    Parameters
    ----------
    q1, q2 : np.ndarray, shape (nq,)
        Start and end joint configurations.
    dq_step : float
        Maximum joint displacement (radians) per interpolation step.

    Returns
    -------
    list of np.ndarray, shape (nq,)
        Waypoints [q1, ..., q2] inclusive, length K+1.
        K >= 1 always (even if q1 == q2).
    """
    max_delta = float(np.max(np.abs(q2 - q1)))
    K = max(1, int(ceil(max_delta / dq_step)))
    return [q1 + (k / K) * (q2 - q1) for k in range(K + 1)]

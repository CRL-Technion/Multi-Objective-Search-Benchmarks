"""
robot.py — Load the Panda robot model and populate the collision model with scene geometry.
"""

import pinocchio as pin
from example_robot_data import load


def _get_srdf_path(robot) -> str:
    """Derive the Panda SRDF path from the URDF path provided by example_robot_data."""
    return robot.urdf.replace("/urdf/panda.urdf", "/srdf/panda.srdf")


def load_robot():
    """
    Load the Franka Panda robot from example_robot_data and reduce it to 7-DOF
    by locking the two finger joints (joints 8 and 9).

    The collision model is returned WITHOUT scene obstacles and WITHOUT
    collision pairs set — call build_scene_geometry() next.

    Returns
    -------
    model : pin.Model
        7-DOF kinematic model (nq=7).
    collision_model : pin.GeometryModel
        Collision geometry model (no collision pairs set yet).
    visual_model : pin.GeometryModel
        Visual geometry model (for MeshCat visualization only).
    q0 : np.ndarray, shape (7,)
        Neutral configuration for the reduced model.
    srdf_path : str
        Absolute path to panda.srdf (needed by build_scene_geometry).
    """
    robot = load("panda")

    # Pinocchio 3.x: buildReducedModel(model, geom_model, joints_to_lock, ref_q)
    model, collision_model = pin.buildReducedModel(
        robot.model, robot.collision_model, [8, 9], robot.q0
    )
    _, visual_model = pin.buildReducedModel(
        robot.model, robot.visual_model, [8, 9], robot.q0
    )

    srdf_path = _get_srdf_path(robot)
    q0 = pin.neutral(model)
    return model, collision_model, visual_model, q0, srdf_path


def build_scene_geometry(
    scene_name: str,
    collision_model: pin.GeometryModel,
    model: pin.Model,
    srdf_path: str,
) -> None:
    """
    Add obstacle geometry objects to *collision_model* in-place, then
    register all collision pairs while disabling adjacent-link pairs
    defined in the SRDF.

    Procedure:
      1. Scene builder adds obstacle GeometryObjects (parentJoint=0).
      2. addAllCollisionPairs() registers every (robot-link, obstacle) pair
         AND every (robot-link, robot-link) self-collision pair.
      3. removeCollisionPairs() reads the SRDF and disables the adjacent-link
         pairs that are always in contact, leaving only meaningful pairs.

    Parameters
    ----------
    scene_name : str
        One of the keys in panda_benchmark.scenes.SCENES.
    collision_model : pin.GeometryModel
        The robot's collision model (mutated in place).
    model : pin.Model
        The reduced (7-DOF) kinematic model (needed by removeCollisionPairs).
    srdf_path : str
        Absolute path to panda.srdf.
    """
    from panda_benchmark.scenes import SCENES

    if scene_name not in SCENES:
        raise ValueError(
            f"Unknown scene '{scene_name}'. Available: {list(SCENES.keys())}"
        )

    # Step 1: add obstacles
    SCENES[scene_name](collision_model)

    # Step 2: register all pairs (self + robot-vs-obstacle)
    collision_model.addAllCollisionPairs()

    # Step 3: disable always-touching adjacent-link pairs from SRDF
    pin.removeCollisionPairs(model, collision_model, srdf_path, False)

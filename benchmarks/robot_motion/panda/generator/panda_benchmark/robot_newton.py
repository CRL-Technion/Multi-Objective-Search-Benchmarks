"""
robot_newton.py — Load the Panda robot model for Newton server (Technion HPC).

This version uses robot-descriptions instead of example-robot-data due to
conda/pip compatibility issues on Newton. The robot model is identical,
just loaded differently.

Key differences from robot.py:
1. Uses robot_descriptions.panda_description instead of example_robot_data.load()
2. Manually builds geometry models with explicit package path
3. Works with pip-installed packages (pin, robot-descriptions)

For local development, use robot.py instead.
"""

import pinocchio as pin
from robot_descriptions import panda_description
import os


def _get_srdf_path() -> str:
    """Derive the Panda SRDF path from the URDF path."""
    urdf_path = panda_description.URDF_PATH
    return urdf_path.replace("/urdf/panda.urdf", "/srdf/panda.srdf")


def load_robot():
    """
    Load the Franka Panda robot from robot_descriptions and reduce it to 7-DOF
    by locking the two finger joints (joints 8 and 9).

    Uses robot-descriptions package (alternative to example-robot-data) which
    is pip-installable and works on Newton HPC cluster.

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
    # Get URDF path from robot_descriptions
    urdf_path = panda_description.URDF_PATH

    # Point to the directory containing 'example-robot-data'
    # This is where robot-descriptions caches the URDF and mesh files
    # The path is: ~/.cache/robot_descriptions/example-robot-data/...
    # We need to point to ~/.cache/robot_descriptions/ for the package:// prefix
    package_dir = os.path.join(
        os.path.expanduser("~"),
        ".cache",
        "robot_descriptions"
    )

    # Build model from URDF
    robot_model = pin.buildModelFromUrdf(urdf_path)

    # Build geometry models with package directory
    # The package:// URIs in the URDF will be resolved relative to package_dir
    robot_collision_model = pin.GeometryModel()
    pin.buildGeomFromUrdf(
        robot_model, urdf_path, pin.COLLISION, robot_collision_model, package_dir
    )

    robot_visual_model = pin.GeometryModel()
    pin.buildGeomFromUrdf(
        robot_model, urdf_path, pin.VISUAL, robot_visual_model, package_dir
    )

    # Get neutral configuration for the full 9-DOF model (7 arm + 2 fingers)
    q0_full = pin.neutral(robot_model)

    # Pinocchio 3.x: buildReducedModel(model, geom_model, joints_to_lock, ref_q)
    # Lock joints 8 and 9 (the two finger joints) to get a 7-DOF arm model
    model, collision_model = pin.buildReducedModel(
        robot_model, robot_collision_model, [8, 9], q0_full
    )
    _, visual_model = pin.buildReducedModel(
        robot_model, robot_visual_model, [8, 9], q0_full
    )

    srdf_path = _get_srdf_path()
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

    This function is identical to the one in robot.py - scene geometry
    is independent of how the robot model is loaded.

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

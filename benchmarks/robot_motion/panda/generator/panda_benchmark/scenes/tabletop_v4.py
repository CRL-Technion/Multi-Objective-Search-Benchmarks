"""
tabletop_v4.py — Low table with overhead shelf on 4 pillars.

Scene layout (all dimensions in metres, Panda base at origin):

    The robot is floor-mounted (base at z = 0). A low table sits at z = 0.10 m
    with objects on it. An overhead shelf at z = 0.70 m is supported by 4 thin
    pillars at the corners of the table, creating a challenging workspace where
    the arm must navigate between vertical obstacles and reach under the shelf.

    Side view:

        ──────────────────────────── shelf (z=0.70)
        |||                      |||
        ||| pillar              |||  pillar
        |||                      |||
          |    [objects]    |
        ──────────────────────────── table surface (z=0.10)
        |||  table legs      |||
    ──────┴──────────────────────────  floor (z=0)
       Robot base

Coordinate conventions (Panda base frame):
    x : forward (into the table)
    y : lateral (left = positive)
    z : up
"""

import numpy as np
import pinocchio as pin
import hppfcl

# Table geometry (low table, wider)
TABLE_SURFACE_Z = 0.10   # low table surface height
TABLE_LX        = 0.70   # table depth  (forward) — spans x=0.30 to x=1.00
TABLE_LY        = 1.40   # table width  (lateral) — wider than v2/v3
TABLE_LZ        = 0.05   # table-top slab thickness
TABLE_CX        = 0.65   # x-centre  (0.65 ± 0.35)
TABLE_CY        = 0.00   # laterally centred
TABLE_CZ        = TABLE_SURFACE_Z - TABLE_LZ / 2  # slab centre z

# Shelf geometry (overhead)
SHELF_Z         = 0.70   # shelf height (robot can reach under it)
SHELF_LX        = 0.70   # same footprint as table
SHELF_LY        = 1.40   # matches wider table
SHELF_LZ        = 0.04   # thin shelf slab
SHELF_CX        = TABLE_CX
SHELF_CY        = TABLE_CY
SHELF_CZ        = SHELF_Z - SHELF_LZ / 2

# Pillar geometry (5 pillars: 4 corners + 1 middle front)
PILLAR_LX       = 0.06   # thin rectangular pillars
PILLAR_LY       = 0.06
PILLAR_LZ       = SHELF_Z - SHELF_LZ / 2 - (TABLE_SURFACE_Z + TABLE_LZ / 2)  # height from table top to shelf bottom
PILLAR_CZ       = TABLE_SURFACE_Z + TABLE_LZ / 2 + PILLAR_LZ / 2  # center z

# Pillar positions (at 4 corners + 1 center front, inset slightly)
PILLAR_OFFSET_X = 0.30   # inset from table edges
PILLAR_OFFSET_Y = 0.62   # wider spacing for wider table

# Object sizes (lx, ly, lz) — on the low table
OBJ_SMALL  = (0.07, 0.07, 0.18)
OBJ_MEDIUM = (0.09, 0.09, 0.22)
OBJ_TALL   = (0.07, 0.11, 0.25)


def build(collision_model: pin.GeometryModel) -> None:
    """
    Add tabletop_v4 scene geometry objects to collision_model in place.

    Geometry
    --------
    table           : low table slab, surface at z = 0.10 m
    shelf           : overhead shelf at z = 0.70 m
    pillar_fl       : front-left pillar
    pillar_fc       : front-center pillar (middle)
    pillar_fr       : front-right pillar
    pillar_bl       : back-left pillar
    pillar_br       : back-right pillar
    obj_left        : medium box on table
    obj_center      : tall box on table
    obj_right       : small box on table
    obj_far         : medium box on table
    obj_mid_left    : small box on table
    obj_far_right   : tall box on table

    Parameters
    ----------
    collision_model : pin.GeometryModel
        The robot's (already-reduced) collision geometry model.
        addAllCollisionPairs() and removeCollisionPairs() are called
        by the caller (build_scene_geometry).
    """
    # Table surface slab (low)
    _add_box(collision_model, "table",
             lx=TABLE_LX, ly=TABLE_LY, lz=TABLE_LZ,
             tx=TABLE_CX, ty=TABLE_CY, tz=TABLE_CZ)

    # Overhead shelf
    _add_box(collision_model, "shelf",
             lx=SHELF_LX, ly=SHELF_LY, lz=SHELF_LZ,
             tx=SHELF_CX, ty=SHELF_CY, tz=SHELF_CZ)

    # 5 pillars: 4 corners + 1 center front
    _add_box(collision_model, "pillar_fl",
             lx=PILLAR_LX, ly=PILLAR_LY, lz=PILLAR_LZ,
             tx=TABLE_CX - PILLAR_OFFSET_X, ty=TABLE_CY + PILLAR_OFFSET_Y, tz=PILLAR_CZ)

    _add_box(collision_model, "pillar_fc",
             lx=PILLAR_LX, ly=PILLAR_LY, lz=PILLAR_LZ,
             tx=TABLE_CX - PILLAR_OFFSET_X, ty=TABLE_CY, tz=PILLAR_CZ)

    _add_box(collision_model, "pillar_fr",
             lx=PILLAR_LX, ly=PILLAR_LY, lz=PILLAR_LZ,
             tx=TABLE_CX - PILLAR_OFFSET_X, ty=TABLE_CY - PILLAR_OFFSET_Y, tz=PILLAR_CZ)

    _add_box(collision_model, "pillar_bl",
             lx=PILLAR_LX, ly=PILLAR_LY, lz=PILLAR_LZ,
             tx=TABLE_CX + PILLAR_OFFSET_X, ty=TABLE_CY + PILLAR_OFFSET_Y, tz=PILLAR_CZ)

    _add_box(collision_model, "pillar_br",
             lx=PILLAR_LX, ly=PILLAR_LY, lz=PILLAR_LZ,
             tx=TABLE_CX + PILLAR_OFFSET_X, ty=TABLE_CY - PILLAR_OFFSET_Y, tz=PILLAR_CZ)

    # Objects on table (tz = TABLE_SURFACE_Z + lz/2)
    lx, ly, lz = OBJ_MEDIUM
    _add_box(collision_model, "obj_left",
             lx=lx, ly=ly, lz=lz,
             tx=0.40, ty=0.25, tz=TABLE_SURFACE_Z + lz / 2)

    lx, ly, lz = OBJ_TALL
    _add_box(collision_model, "obj_center",
             lx=lx, ly=ly, lz=lz,
             tx=0.52, ty=0.00, tz=TABLE_SURFACE_Z + lz / 2)

    lx, ly, lz = OBJ_SMALL
    _add_box(collision_model, "obj_right",
             lx=lx, ly=ly, lz=lz,
             tx=0.40, ty=-0.22, tz=TABLE_SURFACE_Z + lz / 2)

    lx, ly, lz = OBJ_MEDIUM
    _add_box(collision_model, "obj_far",
             lx=lx, ly=ly, lz=lz,
             tx=0.65, ty=0.15, tz=TABLE_SURFACE_Z + lz / 2)

    # Additional obstacles
    lx, ly, lz = OBJ_SMALL
    _add_box(collision_model, "obj_mid_left",
             lx=lx, ly=ly, lz=lz,
             tx=0.55, ty=0.30, tz=TABLE_SURFACE_Z + lz / 2)

    lx, ly, lz = OBJ_TALL
    _add_box(collision_model, "obj_far_right",
             lx=lx, ly=ly, lz=lz,
             tx=0.70, ty=-0.25, tz=TABLE_SURFACE_Z + lz / 2)


def _add_box(
    collision_model: pin.GeometryModel,
    name: str,
    lx: float, ly: float, lz: float,
    tx: float, ty: float, tz: float,
) -> None:
    shape = hppfcl.Box(lx, ly, lz)
    placement = pin.SE3(np.eye(3), np.array([tx, ty, tz]))
    obs = pin.GeometryObject(name, 0, 0, placement, shape)
    collision_model.addGeometryObject(obs)

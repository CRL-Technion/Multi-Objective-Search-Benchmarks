from .tabletop import build as _build_tabletop
from .tabletop_v2 import build as _build_tabletop_v2
from .tabletop_v3 import build as _build_tabletop_v3
from .tabletop_v4 import build as _build_tabletop_v4
from .tabletop_v5 import build as _build_tabletop_v5
from .tabletop_v6 import build as _build_tabletop_v6
from .narrow_passage import build as _build_narrow_passage

SCENES = {
    "tabletop": _build_tabletop,
    "tabletop_v2": _build_tabletop_v2,
    "tabletop_v3": _build_tabletop_v3,
    "tabletop_v4": _build_tabletop_v4,
    "tabletop_v5": _build_tabletop_v5,
    "tabletop_v6": _build_tabletop_v6,
    "narrow_passage": _build_narrow_passage,
}

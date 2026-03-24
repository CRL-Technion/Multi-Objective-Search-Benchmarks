#!/usr/bin/env python3
"""
GUARDS .map  ->  DIMACS graphs with 2 objectives:

Obj1 (c1): geometric length
  - orthogonal: 10
  - diagonal:   14  (≈ sqrt(2)*10)

Obj2 (c2): exposure = MAX guards in the destination cell(s) of the move (integer, clean)
  - orthogonal move u->v: g(v)
  - diagonal move u->v:   max(g(v), g(side1), g(side2))
    where side1=(y, x+dx) and side2=(y+dy, x) (the two cells intersected by the diagonal)

Map encoding (GUARDS generated maps):
  - '@' impassable
  - '0'..'9' => 0..9 guards
  - 'a'..'z' => 10..35 guards

Diagonal validity:
  Diagonal move is allowed only if BOTH side cells are passable (non-point agent intersects 4 cells).

Outputs:
  <prefix>_c1.gr
  <prefix>_c2.gr
  optional: <prefix>.co  (grid coordinates)

Robust header parsing:
  Accepts width/height in any order, with optional ':' and blank lines.
"""

from __future__ import annotations
import argparse
from pathlib import Path
from typing import List, Tuple, Optional


def decode_guard_count(ch: str) -> int:
    if "0" <= ch <= "9":
        return ord(ch) - ord("0")
    if "a" <= ch <= "z":
        return 10 + (ord(ch) - ord("a"))
    if "A" <= ch <= "Z":
        return 10 + (ord(ch) - ord("a"))
    raise ValueError(f"Unsupported cell character: {ch!r}")


def cell_guard_count(ch: str) -> int:
    if ch == "@":
        return -1  # impassable
    return decode_guard_count(ch)


def read_sturtevant_map(path: Path) -> Tuple[int, int, List[str]]:
    with path.open("r", encoding="utf-8", newline=None) as f:

        def next_nonempty():
            while True:
                line = f.readline()
                if line == "":
                    return None
                line = line.strip()
                if line != "":
                    return line

        line1 = next_nonempty()
        if line1 is None or not line1.lower().startswith("type"):
            raise ValueError("Not a Sturtevant .map file (missing 'type ...').")

        H = None
        W = None

        # parse until 'map'
        while True:
            line = next_nonempty()
            if line is None:
                raise ValueError("Unexpected EOF while reading header (missing 'map').")
            if line.lower() == "map":
                break

            parts = line.replace(":", " ").split()
            if len(parts) >= 2:
                key = parts[0].lower()
                val = parts[1]
                if key == "height":
                    H = int(val)
                elif key == "width":
                    W = int(val)

        if H is None or W is None:
            raise ValueError(f"Header missing height/width (got height={H}, width={W}).")

        rows: List[str] = []
        for _ in range(H):
            line = f.readline()
            if line == "":
                raise ValueError("Unexpected EOF while reading grid.")
            line = line.rstrip("\n").rstrip("\r")
            # IMPORTANT: do NOT strip spaces; map lines should be exact width
            if len(line) != W:
                raise ValueError(f"Row length {len(line)} != width {W}")
            rows.append(line)

    return H, W, rows


def node_id(y: int, x: int, W: int) -> int:
    return y * W + x + 1  # 1-based DIMACS


def is_passable(g: int) -> bool:
    return g >= 0


def count_arcs(H: int, W: int, guard: List[List[int]]) -> int:
    dirs = [(-1, 0), (1, 0), (0, -1), (0, 1),
            (-1, -1), (-1, 1), (1, -1), (1, 1)]
    m = 0
    for y in range(H):
        for x in range(W):
            if not is_passable(guard[y][x]):
                continue
            for dy, dx in dirs:
                ny, nx = y + dy, x + dx
                if ny < 0 or ny >= H or nx < 0 or nx >= W:
                    continue
                if not is_passable(guard[ny][nx]):
                    continue

                # diagonal validity: both side cells passable
                if abs(dy) == 1 and abs(dx) == 1:
                    if not (is_passable(guard[y][nx]) and is_passable(guard[ny][x])):
                        continue

                m += 1
    return m


def write_dimacs(
    out_gr1: Path,
    out_gr2: Path,
    out_co: Optional[Path],
    H: int,
    W: int,
    rows: List[str],
) -> None:
    guard = [[cell_guard_count(rows[y][x]) for x in range(W)] for y in range(H)]
    n = H * W
    m = count_arcs(H, W, guard)

    out_gr1.parent.mkdir(parents=True, exist_ok=True)
    out_gr2.parent.mkdir(parents=True, exist_ok=True)

    dirs = [(-1, 0), (1, 0), (0, -1), (0, 1),
            (-1, -1), (-1, 1), (1, -1), (1, 1)]

    with out_gr1.open("w", encoding="utf-8") as f1, out_gr2.open("w", encoding="utf-8") as f2:
        f1.write("c objective 1: geometric path length (orth=10, diag=14)\n")
        f1.write(f"p sp {n} {m}\n")

        f2.write("c objective 2: exposure = max guards in destination cell(s) of the move (integer)\n")
        f2.write(f"p sp {n} {m}\n")

        for y in range(H):
            for x in range(W):
                gu = guard[y][x]
                if not is_passable(gu):
                    continue
                u = node_id(y, x, W)

                for dy, dx in dirs:
                    ny, nx = y + dy, x + dx
                    if ny < 0 or ny >= H or nx < 0 or nx >= W:
                        continue
                    gv = guard[ny][nx]
                    if not is_passable(gv):
                        continue

                    if abs(dy) + abs(dx) == 1:
                        # orthogonal
                        c1 = 10
                        c2 = gv
                    else:
                        # diagonal: require side cells passable
                        g_side1 = guard[y][nx]  # (y, x+dx)
                        g_side2 = guard[ny][x]  # (y+dy, x)
                        if not (is_passable(g_side1) and is_passable(g_side2)):
                            continue
                        c1 = 14
                        c2 = max(gv, g_side1, g_side2)

                    v = node_id(ny, nx, W)
                    f1.write(f"a {u} {v} {c1}\n")
                    f2.write(f"a {u} {v} {c2}\n")

    if out_co is not None:
        out_co.parent.mkdir(parents=True, exist_ok=True)
        with out_co.open("w", encoding="utf-8") as fc:
            fc.write("c node coordinates (x y) for the grid\n")
            fc.write(f"p aux sp co {n}\n")
            for y in range(H):
                for x in range(W):
                    i = node_id(y, x, W)
                    fc.write(f"v {i} {x} {y}\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("map_file", type=Path, help="Input GUARDS .map file (Sturtevant format).")
    ap.add_argument("--out_prefix", type=Path, required=True,
                    help="Output prefix. Produces <prefix>_c1.gr and <prefix>_c2.gr (and optional .co).")
    ap.add_argument("--write_co", action="store_true", help="Also write <prefix>.co with grid coordinates.")
    args = ap.parse_args()

    H, W, rows = read_sturtevant_map(args.map_file)

    out_gr1 = Path(str(args.out_prefix) + "_c1.gr")
    out_gr2 = Path(str(args.out_prefix) + "_c2.gr")
    out_co = Path(str(args.out_prefix) + ".co") if args.write_co else None

    write_dimacs(out_gr1, out_gr2, out_co, H, W, rows)

    print("Wrote:")
    print(f"  {out_gr1}")
    print(f"  {out_gr2}")
    if out_co:
        print(f"  {out_co}")


if __name__ == "__main__":
    main()

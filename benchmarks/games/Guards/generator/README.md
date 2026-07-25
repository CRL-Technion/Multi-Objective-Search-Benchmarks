# Guards Game Maps Generator

Code to convert GUARDS benchmark maps into multi-objective graphs.

## Setup

**Dependencies:**
- Python 3.7+ (uses only standard library)

No additional packages required.

## Download Map Files

First, download the required map files from the GUARDS benchmark repository:

**Repository:** https://github.com/Sajjad-moghadam/Guards/tree/main/All_maps

**Required maps:**
- `64room_000_16_1024.map`
- `AR0300SR_16_2048.map`
- `DarkContinent_16_2048.map`
- `FireWalker_12_1024.map`
- `IceMountain_16_2048.map`
- `London_1_1024_32_2048.map`
- `Sydney_2_1024_32_2048.map`
- `dragonfire_16_2048.map`
- `maze512-32-9_16_1024.map`
- `orz100d_12_2048.map`
- `random512-20-1_16_2048.map`
- `random512-40-5_16_2048.map`

Download these twelve `.map` files and place them in the `generator/` directory (or specify their path when running).

**Note:** 10 of the 12 maps' generated `.gr` files are already included in `../maps/`, so you only need to regenerate `London_1_1024_32_2048` and `Sydney_2_1024_32_2048` -- their `.gr` files exceed GitHub's 100MB file size limit and are excluded from this repository (a platform size limit, not a licensing restriction like DIMACS).

## Generating the Benchmarks

The script `guards_map_to_dimacs_len_avgguards.py` converts GUARDS `.map` files to DIMACS format with 2 objectives.

**Example usage:**

```bash
# Repeat for each of the 12 maps, e.g. for 64room:
python guards_map_to_dimacs_len_avgguards.py \
    64room_000_16_1024.map \
    --out_prefix ../maps/64room_000_16_1024/64room_000_16_1024
```

Run the same command for each of the other 11 maps, substituting the map filename and `--out_prefix` accordingly.

**Optional:** Include `--write_co` to also generate coordinate files (`.co`) for visualization.

**Outputs:**
- `<prefix>_c1.gr` — Objective 1 (geometric path length)
- `<prefix>_c2.gr` — Objective 2 (guard exposure)
- `<prefix>.co` — Grid coordinates (if `--write_co` specified)

## Map Format

**GUARDS map encoding (Sturtevant format):**
- `@` — Impassable cell
- `0`-`9` — 0-9 guards
- `a`-`z` — 10-35 guards

## Objectives

**Objective 1 (c1): Geometric path length**
- Orthogonal moves: cost = 10
- Diagonal moves: cost = 14 (≈ √2 × 10)

**Objective 2 (c2): Guard exposure**
- Orthogonal move u→v: `c2 = guards(v)`
- Diagonal move u→v: `c2 = max(guards(v), guards(side1), guards(side2))`
  - Where `side1` and `side2` are the two cells intersected by the diagonal

**Diagonal validity:**
- Diagonal moves are only allowed if BOTH side cells are passable (non-point agent constraint)

## Graph Properties

- 8-connectivity (orthogonal + diagonal moves)
- Directed graph (arcs in both directions for passable moves)
- 1-indexed nodes (DIMACS format)
- Node ID: `node_id = y × width + x + 1`

## Data Sources

- **GUARDS benchmark:** https://github.com/Sajjad-moghadam/Guards/tree/main
- **Paper:** Harabor, D., Moghadam, S., & Stuckey, P. J. (2024). Guards: Benchmarks for Weighted Grid-Based Pathfinding. Journal of Experimental Algorithmics.

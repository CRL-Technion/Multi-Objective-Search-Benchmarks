# Random Cost Grid Generator

Code to generate rectangular 2D grid graphs with random arc costs.

## Setup

**Dependencies:**
- Python 3.7+ (standard library only)

No additional packages required.

## Generating the Benchmarks

The script `generate_grids.py` generates all 49 grid instances for 2, 3, or 4 objectives.

**Basic usage:**
```bash
# Generate all variants (2, 3, and 4 objectives)
python generate_grids.py
```

**Generate specific number of objectives:**
```bash
# Generate only 2-objective grids
python generate_grids.py 2

# Generate only 3-objective grids
python generate_grids.py 3

# Generate only 4-objective grids
python generate_grids.py 4
```

**This generates 49 grids (G01-G49) per objective variant:**
- G01: 300×300
- G02: 300×350
- ...
- G49: 600×600

## Output Structure

Graphs are saved in `graphs/` subdirectories:

```
generator/
└── graphs/
    ├── 2obj/
    │   ├── G01_cost1.gr
    │   ├── G01_cost2.gr
    │   ├── G02_cost1.gr
    │   ├── G02_cost2.gr
    │   └── ... (49 grids × 2 objectives)
    ├── 3obj/
    │   └── ... (49 grids × 3 objectives)
    └── 4obj/
        └── ... (49 grids × 4 objectives)
```

After generation, move files to the benchmark maps directory:

```bash
# Move generated graphs to maps
mv graphs/* ../maps/
```

## Grid Construction

The generator creates rectangular 2D grids with:
- **Dimensions:** Width × Height, both multiples of 50 in range [300, 600]
- **49 grids total:** 7 widths × 7 heights (G01-G49)
- **Special source node:** ID=0, connected to entire leftmost column (x=0)
- **Special target node:** ID=width×height+1, connected from entire rightmost column (x=width-1)
- **4-connectivity:** Each internal node connected to right and down neighbors
- **Arc costs:** Random integers in [1, 10] per objective (independent)
- **Fixed seed:** 42 (reproducible generation)
- **Variants:** 2, 3, or 4 objectives

**Node numbering:**
- Source: 0
- Grid nodes: 1 to width×height (row-major order: `node_id = y × width + x + 1`)
- Target: width×height+1

**Graph properties:**
- Total nodes: width×height + 2 (grid + source + target)
- Total arcs: 2×height + (width-1)×height + width×(height-1)
- All queries: s=0 → t=width×height+1

## References

Random-cost grid construction with source/target auxiliary nodes. This construction has been widely adopted as a standard benchmark in the multi-objective shortest path literature.

# Random Cost Grid Benchmark

Multi-objective shortest path benchmark based on rectangular 2D grid graphs with random arc costs.

## Structure

```
random_cost_grid/
├── maps/
│   ├── 2obj/        # 2-objective grids
│   └── 3obj/        # 3-objective grids
├── query_data/
│   ├── 2obj/        # Query pairs + solver stats for 2-objective grids
│   └── 3obj/        # Query pairs + solver stats for 3-objective grids
└── pareto_fronts/
    ├── 2obj/        # Optimal solutions for 2-objective queries
    └── 3obj/        # Optimal solutions for 3-objective queries
```

## Data Description

### Maps

Rectangular 2D directed grids with random arc costs. Each grid node has arcs only to its right and down neighbors, so every graph is acyclic.

**Note:** Map files must be generated using the generator script. See `generator/README.md` for instructions.

**Grid Instances:**
- 49 grids total (G01–G49) across 2 objective variants (2obj, 3obj)
- Dimensions: width × height, both multiples of 50 in range [300, 600]

| Grid Group | Height | Width Variants | Nodes | Arcs |
|------------|--------|----------------|-------|------|
| G01–G07 | 300 | 300, 350, …, 600 | 90,002–180,002 | 180,000–359,700 |
| G08–G14 | 350 | 300, 350, …, 600 | 105,002–210,002 | 210,050–419,750 |
| G15–G21 | 400 | 300, 350, …, 600 | 120,002–240,002 | 240,100–479,800 |
| G22–G28 | 450 | 300, 350, …, 600 | 135,002–270,002 | 270,150–539,850 |
| G29–G35 | 500 | 300, 350, …, 600 | 150,002–300,002 | 300,200–599,900 |
| G36–G42 | 550 | 300, 350, …, 600 | 165,002–330,002 | 330,250–659,950 |
| G43–G49 | 600 | 300, 350, …, 600 | 180,002–360,002 | 360,300–720,000 |

**Graph Structure:**
- Special source node `s` (ID=0): connects to entire leftmost column
- Grid nodes: numbered 1 to width×height (row-major order)
- Special target node `t` (ID=width×height+1): connected from entire rightmost column
- All queries run from `s → t`

**Arc Costs:**
- Random integers in [1, 10] per objective, fixed seed 42 for reproducibility
- Variants: 2 or 3 objectives (independent per objective)
- Objective correlation: ~0.00 (fully independent by construction)

**File Naming:**
- `G{XX}_cost{Y}.gr` — grid instance XX, objective Y

**File formats:** See [FORMATS.md](../../../FORMATS.md) for graph, query, and Pareto front file specifications.

### Queries

- 49 grids × 1 query each = 49 queries per variant (fixed `s → t` query)
- Query CSV includes additional `grid` field to identify which grid instance

### Pareto Fronts

Exact ($\varepsilon = 0$) Pareto-front statistics, computed with NWMOA* under a 24-hour per-query timeout (see [FORMATS.md](../../../FORMATS.md#algorithm)). All 49 queries in both variants completed within the timeout.

| Variant | Mean | Median | Min | Max |
|---------|------|--------|-----|-----|
| 2 Objectives | 559.47 | 563.00 | 329 | 779 |
| 3 Objectives | 153,655.45 | 139,474.00 | 42,087 | 313,847 |


## Source

Synthetic benchmark based on random-cost grid construction with source/target auxiliary nodes. This construction has been widely adopted as a standard benchmark in the multi-objective shortest path literature.

# Random Cost Grid Benchmark

Multi-objective shortest path benchmark based on rectangular 2D grid graphs with random arc costs.

## Structure

```
random_cost_grid/
├── maps/
│   ├── 2obj/        # 2-objective grids
│   ├── 3obj/        # 3-objective grids
│   └── 4obj/        # 4-objective grids
├── queries/
│   ├── 2obj/        # Query pairs for 2-objective grids
│   ├── 3obj/        # Query pairs for 3-objective grids
│   └── 4obj/        # Query pairs for 4-objective grids
└── pareto_fronts/
    ├── 2obj/        # Optimal solutions for 2-objective queries
    ├── 3obj/        # Optimal solutions for 3-objective queries
    └── 4obj/        # Optimal solutions for 4-objective queries
```

## Data Description

### Maps

Rectangular 2D grids with 4-connectivity (right and down neighbors) and random arc costs.

**Note:** Map files must be generated using the generator script. See `generator/README.md` for instructions.

**Grid Instances:**
- 49 grids total (G01–G49) across 3 objective variants (2obj, 3obj, 4obj)
- Dimensions: width × height, both multiples of 50 in range [300, 600]

| Grid Group | Height | Width Variants | Nodes | Arcs |
|------------|--------|----------------|-------|------|
| G01–G07 | 300 | 300, 350, …, 600 | 90,002–180,002 | 359,400–718,800 |
| G08–G14 | 350 | 300, 350, …, 600 | 105,002–210,002 | 419,400–838,800 |
| G15–G21 | 400 | 300, 350, …, 600 | 120,002–240,002 | 479,400–958,800 |
| G22–G28 | 450 | 300, 350, …, 600 | 135,002–270,002 | 539,400–1,078,800 |
| G29–G35 | 500 | 300, 350, …, 600 | 150,002–300,002 | 599,400–1,198,800 |
| G36–G42 | 550 | 300, 350, …, 600 | 165,002–330,002 | 659,400–1,318,800 |
| G43–G49 | 600 | 300, 350, …, 600 | 180,002–360,002 | 719,400–1,438,800 |

**Graph Structure:**
- Special source node `s` (ID=0): connects to entire leftmost column
- Grid nodes: numbered 1 to width×height (row-major order)
- Special target node `t` (ID=width×height+1): connected from entire rightmost column
- All queries run from `s → t`

**Arc Costs:**
- Random integers in [1, 10] per objective, fixed seed 42 for reproducibility
- Variants: 2, 3, or 4 objectives (independent per objective)
- Objective correlation: ~0.00 (fully independent by construction)

**File Naming:**
- `G{XX}_cost{Y}.gr` — grid instance XX, objective Y

**File formats:** See [FORMATS.md](../../../FORMATS.md) for graph, query, and Pareto front file specifications.

### Queries

- 49 grids × 4 epsilon values = 196 queries per variant
- Query CSV includes additional `grid` field to identify which grid instance

### Pareto Fronts

**Pareto front statistics:**

#### 2 Objectives

| eps | Mean | Median | Min | Max |
|-----|------|--------|-----|-----|
| 0.00 | 269.61 | 238.00 | 135 | 540 |
| 0.01 | 31.08 | 29.00 | 16 | 48 |
| 0.05 | 7.90 | 7.00 | 4 | 12 |
| 0.10 | 4.53 | 5.00 | 2 | 6 |

#### 3 Objectives

| eps | Mean | Median | Min | Max |
|-----|------|--------|-----|-----|
| 0.00 | 1296.10 | 1305.00 | 603 | 2072 |
| 0.01 | 56.63 | 53.00 | 25 | 103 |
| 0.05 | 5.55 | 5.00 | 2 | 10 |
| 0.10 | 2.41 | 2.00 | 1 | 4 |

#### 4 Objectives

| eps | Mean | Median | Min | Max |
|-----|------|--------|-----|-----|
| 0.00 | 1660.49 | 1653.00 | 568 | 2853 |
| 0.01 | 36.76 | 29.00 | 10 | 96 |
| 0.05 | 2.53 | 2.00 | 1 | 7 |
| 0.10 | 1.47 | 1.00 | 1 | 4 |


## Source

Synthetic benchmark based on random-cost grid construction with source/target auxiliary nodes. This construction has been widely adopted as a standard benchmark in the multi-objective shortest path literature.

# DIMACS Road Network Benchmark

Multi-objective shortest path benchmark based on DIMACS road networks.

## Structure

```
DIMACS/
├── maps/
│   ├── NY/          # New York road network
│   └── FLA/         # Florida road network
├── queries/
│   ├── NY/          # Query pairs for New York
│   └── FLA/         # Query pairs for Florida
└── pareto_fronts/
    ├── NY/          # Optimal solutions for NY queries
    └── FLA/         # Optimal solutions for FLA queries
```

## Data Description

### Maps

Road network graphs from the 9th DIMACS Implementation Challenge (TIGER/Line networks).

**Note:** Map files are not included in this repository. See `generator/README.md` for download instructions.

**Graph Instances:**

| Map | Nodes | Arcs | Region |
|-----|-------|------|--------|
| NY  | 264,346 | 733,846 | New York |
| FLA | 1,070,376 | 2,712,798 | Florida |

**Objectives (must be loaded in this order):**
1. `USA-road-t.{MAP}.gr` — Travel time (seconds)
2. `USA-road-d.{MAP}.gr` — Distance (meters)

**Properties:**
- Directed graph (most roads appear as bidirectional pairs)
- Strongly connected (DIMACS preprocessing guarantees reachability)
- Integer costs, 1-indexed nodes

**Objective correlation:** ~0.96–0.97 (strong positive) — longer roads tend to take more time.

**File formats:** See [FORMATS.md](../../../FORMATS.md) for graph, query, and Pareto front file specifications.

### Queries

- 100 random source-target pairs × 4 epsilon values = 400 queries per map
- All 400 queries completed successfully (0% disconnected pairs)

### Pareto Fronts

**Pareto front statistics:**

#### NY (264K nodes, 734K arcs)

| eps | Mean | Median | Min | Max |
|-----|------|--------|-----|-----|
| 0.00 | 156.79 | 93.50 | 3 | 808 |
| 0.01 | 8.26 | 8.00 | 1 | 19 |
| 0.05 | 2.73 | 3.00 | 1 | 7 |
| 0.10 | 1.79 | 2.00 | 1 | 5 |

#### FLA (1.07M nodes, 2.71M arcs)

| eps | Mean | Median | Min | Max |
|-----|------|--------|-----|-----|
| 0.00 | 417.31 | 235.00 | 2 | 2110 |
| 0.01 | 4.48 | 4.00 | 1 | 10 |
| 0.05 | 1.67 | 2.00 | 1 | 3 |
| 0.10 | 1.26 | 1.00 | 1 | 2 |

The high distance–travel_time correlation keeps exact Pareto fronts modest in size; approximate fronts (eps ≥ 0.01) collapse to very few solutions.


## Source

Based on the 9th DIMACS Implementation Challenge road networks:

> Demetrescu, C., Goldberg, A. V., & Johnson, D. S. (Eds.). *The Shortest Path Problem: Ninth DIMACS Implementation Challenge*. American Mathematical Society, 2009.

Download: http://www.dis.uniroma1.it/challenge9/

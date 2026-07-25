# DIMACS Road Network Benchmark

Multi-objective shortest path benchmark based on DIMACS road networks.

## Structure

```
DIMACS/
├── maps/
│   ├── NY/          # New York road network
│   └── FLA/         # Florida road network
├── query_data/
│   ├── NY/          # Query pairs + solver stats for New York
│   └── FLA/         # Query pairs + solver stats for Florida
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

- 100 fixed source-target pairs per map, sampled uniformly at random
- All 200 queries (both maps) completed within the 24-hour reference-solution timeout (0% disconnected pairs)

### Pareto Fronts

Exact ($\varepsilon = 0$) Pareto-front statistics, computed with NWMOA* (see [FORMATS.md](../../../FORMATS.md#algorithm)):

| Map | Mean | Median | Min | Max |
|-----|------|--------|-----|-----|
| NY (264K nodes, 734K arcs) | 156.79 | 93.50 | 3 | 808 |
| FLA (1.07M nodes, 2.71M arcs) | 511.11 | 241.00 | 2 | 3856 |

The high distance–travel_time correlation keeps exact Pareto fronts modest in size relative to benchmarks with more independent objectives.


## Source

Based on the 9th DIMACS Implementation Challenge road networks:

> Demetrescu, C., Goldberg, A. V., & Johnson, D. S. (Eds.). *The Shortest Path Problem: Ninth DIMACS Implementation Challenge*. American Mathematical Society, 2009.

Download: http://www.dis.uniroma1.it/challenge9/

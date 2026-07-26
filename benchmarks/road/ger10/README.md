# GER10 Road Network Benchmark

Multi-objective shortest path benchmark based on German road network with 10 objectives.

## Structure

```
ger10/
├── maps/
│   └── ger10_10000/     # German road network (10,000 nodes)
├── query_data/
│   └── ger10_10000/     # Query pairs + solver stats
└── pareto_fronts/
    └── ger10_10000/     # Optimal solutions
```

## Data Description

### Maps

Road network graphs derived from OpenStreetMap (OSM) with SRTM elevation data.

**Note:** Map files are included in this repository. The `generator/` directory contains scripts to regenerate them from the source dataset if needed.

**Graph Instances:**

| Instance | Nodes | Arcs | Description |
|----------|-------|------|-------------|
| ger10_connected_10000 | 10,000 | 19,164 | BFS subgraph from node 100,000 |

**Objectives (must be loaded in this order):**

1. `ger10_distance_connected_10000.gr` — Distance (meters)
2. `ger10_travel_time_connected_10000.gr` — Travel time (seconds)
3. `ger10_ascent_connected_10000.gr` — Positive height difference (0 for downhill edges)
4. `ger10_large_roads_connected_10000.gr` — Distance on large roads (highways)
5. `ger10_medium_roads_connected_10000.gr` — Distance on medium roads
6. `ger10_small_roads_connected_10000.gr` — Distance on small village streets
7. `ger10_gas_price_connected_10000.gr` — Fuel cost (0.1 cent precision)
8. `ger10_energy_connected_10000.gr` — Electric vehicle energy consumption (Watts)
9. `ger10_unit_connected_10000.gr` — Uniform 1 per edge (distinguishes curvy vs straight routes)
10. `ger10_quietness_connected_10000.gr` — Penalty for large roads and city centers

**Properties:**
- Directed graph (one-way streets as single arcs; most roads are bidirectional pairs)
- Weakly connected (BFS extraction does not guarantee strong connectivity — 3 out of 100 source-target pairs have no directed path, resulting in 3 queries with an empty, size-0 Pareto front)
- Integer costs, 1-indexed nodes

**Objective correlation (connected_10000, 19,164 edges):**

| Category | Examples |
|----------|---------|
| Strong Positive (> 0.7) | distance–small_roads (0.98), distance–energy (0.98), distance–gas_price (0.97), distance–travel_time (0.85), large_roads–unit (0.84) |
| Moderate Positive (0.3–0.7) | medium_roads–unit (0.42) |
| Weak/None (< 0.3) | quietness–* (0.00 with all), ascent–* (≤ 0.19) |

**File formats:** See [FORMATS.md](../../../FORMATS.md) for graph, query, and Pareto front file specifications.

### Queries
- 100 fixed source-target pairs, sampled uniformly at random
- 3 out of 100 pairs are disconnected due to directed connectivity gaps in the BFS-extracted subgraph (retained as queries with an empty, size-0 Pareto front, not removed from the query set)

### Pareto Fronts

Objective order: distance, travel_time, ascent, large_roads, medium_roads, small_roads, gas_price, energy, unit, quietness

Exact ($\varepsilon = 0$) Pareto-front statistics, computed with NWMOA* under a 24-hour per-query timeout (see [FORMATS.md](../../../FORMATS.md#algorithm)). 3 further queries (distinct from the 3 disconnected pairs above) reached the timeout and have `status=timeout` with no published front in `ger10_connected_10000_queries_solver_stats.csv`; statistics below are computed over the remaining 97 completed queries.

| Completed / Total | Mean | Median | Min | Max |
|--------------------|------|--------|-----|-----|
| 97 / 100 | 15,424.63 | 2,734.00 | 0 | 211,259 |

The very large front sizes reflect the 10-objective problem space; the near-zero correlation of several objective pairs (see correlation table above) prevents dominance from collapsing the front the way it does for the 2-objective DIMACS benchmarks.


## Source

Based on the German road network with multiple cost metrics for multi-objective pathfinding research.

> Funke, S., Laue, S., Storandt, S. (2017). *Personal Routes with High-Dimensional Costs and Dynamic Approximation Guarantees*. In 16th International Symposium on Experimental Algorithms (SEA 2017).

**Data sources:**
- Road network: OpenStreetMap (© OpenStreetMap contributors, ODbL license)
- Elevation data: SRTM (Shuttle Radar Topography Mission)

The `ger10_connected_10000` subgraph is a connected component of 10,000 nodes extracted via BFS from node 100,000 of the original German road network, with nodes remapped to contiguous IDs.

Original dataset: https://www.dropbox.com/s/tclrjdkfhabu27h/ger10.zip

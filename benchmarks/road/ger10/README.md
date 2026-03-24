# GER10 Road Network Benchmark

Multi-objective shortest path benchmark based on German road network with 10 objectives.

## Structure

```
ger10/
├── maps/
│   └── ger10_10000/     # German road network (10,000 nodes)
├── queries/
│   └── ger10_10000/     # Query pairs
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
- Weakly connected (BFS extraction does not guarantee strong connectivity — 3 out of 100 source-target pairs have no directed path, resulting in 12 out of 400 total queries with 0 solutions)
- Integer costs, 1-indexed nodes

**Objective correlation (connected_10000, 19,164 edges):**

| Category | Examples |
|----------|---------|
| Strong Positive (> 0.7) | distance–small_roads (0.98), distance–energy (0.98), distance–gas_price (0.97), distance–travel_time (0.85), large_roads–unit (0.84) |
| Moderate Positive (0.3–0.7) | medium_roads–unit (0.42) |
| Weak/None (< 0.3) | quietness–* (0.00 with all), ascent–* (≤ 0.19) |

**File formats:** See [FORMATS.md](../../../FORMATS.md) for graph, query, and Pareto front file specifications.

### Queries
- 100 random source-target pairs × 4 epsilon values = 400 queries
- 12 out of 400 queries (3%) return 0 paths due to directed connectivity gaps in the BFS-extracted subgraph

### Pareto Fronts

Objective order: distance, travel_time, ascent, large_roads, medium_roads, small_roads, gas_price, energy, unit, quietness

**Pareto front statistics (eps=0.00):**

| eps | Mean | Median | Min | Max |
|-----|------|--------|-----|-----|
| 0.00 | 951.96 | 896.50 | 0 | 2958 |
| 0.01 | 494.79 | 413.50 | 0 | 1687 |
| 0.05 | 124.59 | 106.50 | 0 | 533 |
| 0.10 | 58.17 | 42.50 | 0 | 260 |

Note: Statistics include 3 disconnected source-target pairs (12 queries with 0 solutions across 4 epsilon values). The very large front sizes reflect the 10-objective problem space.


## Source

Based on the German road network with multiple cost metrics for multi-objective pathfinding research.

> Funke, S., Laue, S., Storandt, S. (2017). *Personal Routes with High-Dimensional Costs and Dynamic Approximation Guarantees*. In 16th International Symposium on Experimental Algorithms (SEA 2017).

**Data sources:**
- Road network: OpenStreetMap (© OpenStreetMap contributors, ODbL license)
- Elevation data: SRTM (Shuttle Radar Topography Mission)

The `ger10_connected_10000` subgraph is a connected component of 10,000 nodes extracted via BFS from node 100,000 of the original German road network, with nodes remapped to contiguous IDs.

Original dataset: https://www.dropbox.com/s/tclrjdkfhabu27h/ger10.zip

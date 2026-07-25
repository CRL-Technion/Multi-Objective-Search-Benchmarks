# Guards Game Maps Benchmark

2-objective shortest path benchmark derived from real game maps, trading off path length against guard exposure.

## Structure

```
Guards/
├── maps/       # 12 maps, each with 2 objective files (_c1.gr, _c2.gr)
├── query_data/ # one subdirectory per map (queries + solver stats)
└── pareto_fronts/  # one subdirectory per map
```

Maps: `64room_000_16_1024`, `AR0300SR_16_2048`, `DarkContinent_16_2048`, `FireWalker_12_1024`, `IceMountain_16_2048`, `London_1_1024_32_2048`, `Sydney_2_1024_32_2048`, `dragonfire_16_2048`, `maze512-32-9_16_1024`, `orz100d_12_2048`, `random512-20-1_16_2048`, `random512-40-5_16_2048`

## Data Description

### Maps

Directed graphs derived from GUARDS game maps using 8-connectivity (orthogonal + diagonal moves).

**Note on raw graph files:** 10 of the 12 maps' graph files (`_c1.gr`/`_c2.gr`) are included directly. `London_1_1024_32_2048` and `Sydney_2_1024_32_2048` are excluded, each exceeding GitHub's 100MB per-file limit (~102-108MB per objective file) -- unlike DIMACS, this is a platform size limit, not a licensing restriction. Regenerate them locally with the `generator/` scripts (see `generator/README.md`); their queries and reference Pareto fronts are unaffected and included as normal.

**Graph Instances:**

| Map | Grid Size | Nodes | Arcs |
|-----|-----------|-------|------|
| 64room_000_16_1024 | 512×512 | 262,144 | 1,984,374 |
| AR0300SR_16_2048 | 512×512 | 262,144 | 407,658 |
| DarkContinent_16_2048 | 512×768 | 393,216 | 2,279,828 |
| FireWalker_12_1024 | 384×512 | 196,608 | 1,138,856 |
| IceMountain_16_2048 | 512×512 | 262,144 | 1,496,188 |
| London_1_1024_32_2048 | 1024×1024 | 1,048,576 | 5,993,294 |
| Sydney_2_1024_32_2048 | 1024×1024 | 1,048,576 | 5,977,116 |
| dragonfire_16_2048 | 512×512 | 262,144 | 1,250,354 |
| maze512-32-9_16_1024 | 512×512 | 262,144 | 1,980,234 |
| orz100d_12_2048 | 412×395 | 162,740 | 1,026,110 |
| random512-20-1_16_2048 | 512×512 | 262,144 | 1,098,446 |
| random512-40-5_16_2048 | 512×512 | 262,144 | 512,964 |

**Objectives (must be loaded in this order):**
- `{MAP_NAME}_c1.gr` — Path length: orthogonal moves cost 10, diagonal moves cost 14 (approximating Euclidean distances)
- `{MAP_NAME}_c2.gr` — Guard exposure: models the number of guards observing a region. For each vertex, the exposure is defined as the maximum number of guards observing the cell. For orthogonal moves, the exposure cost equals the guard value of the destination cell. For diagonal moves, exposure equals the maximum guard value among the destination cell and the two intermediate side cells crossed by the diagonal. Diagonal moves are allowed only when both side cells are passable.

**Objective correlation:** near-independent across all 12 maps (mean $\rho = 0.062$, max $\rho = 0.123$, observed for `random512-20-1`) — path length depends on grid geometry while guard exposure depends on guard placement.

**File Naming:**
- `{MAP_NAME}_c1.gr` — path length objective
- `{MAP_NAME}_c2.gr` — guard exposure objective

**File formats:** See [FORMATS.md](../../../FORMATS.md) for graph, query, and Pareto front file specifications.

### Queries

- 100 fixed source-target pairs per map (1,200 total across all 12 maps)
- Sources and targets sampled uniformly from passable cells
- Some sampled pairs are disconnected; these are retained as queries with an empty, size-0 Pareto front (see Min column below), not removed from the query set

### Pareto Fronts

Exact ($\varepsilon = 0$) Pareto-front statistics, computed with NWMOA* under a 24-hour per-query timeout (see [FORMATS.md](../../../FORMATS.md#algorithm)). All 1,200 queries across all 12 maps completed within the timeout.

| Map | Mean | Median | Min | Max |
|-----|------|--------|-----|-----|
| 64room_000_16_1024 | 97.22 | 89.50 | 0 | 265 |
| AR0300SR_16_2048 | 27.86 | 18.50 | 0 | 122 |
| DarkContinent_16_2048 | 108.83 | 98.00 | 0 | 442 |
| FireWalker_12_1024 | 73.06 | 62.50 | 0 | 225 |
| IceMountain_16_2048 | 167.53 | 130.50 | 0 | 542 |
| London_1_1024_32_2048 | 194.01 | 177.50 | 0 | 654 |
| Sydney_2_1024_32_2048 | 179.70 | 141.50 | 2 | 807 |
| dragonfire_16_2048 | 91.94 | 81.00 | 1 | 260 |
| maze512-32-9_16_1024 | 259.00 | 223.50 | 3 | 798 |
| orz100d_12_2048 | 85.67 | 78.50 | 2 | 298 |
| random512-20-1_16_2048 | 93.52 | 88.00 | 9 | 274 |
| random512-40-5_16_2048 | 42.77 | 0.00 | 0 | 265 |

Note: Min=0 indicates at least one disconnected source/target pair among that map's 100 queries.

## Source

Maps taken from the GUARDS benchmark for weighted grid-based pathfinding:

> Harabor, D., Moghadam, S., & Stuckey, P. J. (2024). *Guards: Benchmarks for Weighted Grid-Based Pathfinding*. Journal of Experimental Algorithmics.

Repository: https://github.com/Sajjad-moghadam/Guards/tree/main

Each map encodes how many guards can see each cell using the Sturtevant `.map` format.

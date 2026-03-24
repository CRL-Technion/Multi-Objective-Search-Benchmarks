# Guards Game Maps Benchmark

2-objective shortest path benchmark derived from real game maps, trading off path length against guard exposure.

## Structure

```
Guards/
├── maps/
│   ├── 64room_000_16_1024/    # 2 objective files (_c1.gr, _c2.gr)
│   ├── FireWalker_12_1024/
│   └── maze512-32-9_16_1024/
├── queries/
│   ├── 64room_000_16_1024/
│   ├── FireWalker_12_1024/
│   └── maze512-32-9_16_1024/
└── pareto_fronts/
    ├── 64room_000_16_1024/
    ├── FireWalker_12_1024/
    └── maze512-32-9_16_1024/
```

## Data Description

### Maps

Directed graphs derived from GUARDS game maps using 8-connectivity (orthogonal + diagonal moves).

**Graph Instances:**

| Map | Grid Size | Nodes | Arcs | Map Type |
|-----|-----------|-------|------|----------|
| 64room_000_16_1024 | 512×512 | 262,144 | 1,984,374 | Room-based |
| FireWalker_12_1024 | 384×512 | 196,608 | 1,138,856 | Open terrain |
| maze512-32-9_16_1024 | 512×512 | 262,144 | 1,980,234 | Maze |

**Objectives (must be loaded in this order):**
- `{MAP_NAME}_c1.gr` — Path length: orthogonal moves cost 10, diagonal moves cost 14 (approximating Euclidean distances)
- `{MAP_NAME}_c2.gr` — Guard exposure: models the number of guards observing a region. For each vertex, the exposure is defined as the maximum number of guards observing the cell. For orthogonal moves, the exposure cost equals the guard value of the destination cell. For diagonal moves, exposure equals the maximum guard value among the destination cell and the two intermediate side cells crossed by the diagonal. Diagonal moves are allowed only when both side cells are passable.

**Objective correlation:** ~0.05–0.06 (nearly independent) across all maps — path length depends on grid geometry while guard exposure depends on guard placement.

**File Naming:**
- `{MAP_NAME}_c1.gr` — path length objective
- `{MAP_NAME}_c2.gr` — guard exposure objective

**File formats:** See [FORMATS.md](../../../FORMATS.md) for graph, query, and Pareto front file specifications.

### Queries

- 100 source-target pairs × 4 epsilon values = 400 queries per map
- Sources and targets sampled uniformly from passable cells

### Pareto Fronts

**Pareto Front Size Statistics**

Results from NAMOA*dr across all epsilon values, 100 queries per map:

### eps=0.00 (Exact Pareto Front)

| Map | Mean | Median | Min | Max |
|-----|------|--------|-----|-----|
| 64room_000_16_1024 | 94.73 | 89.50 | 0 | 265 |
| FireWalker_12_1024 | 73.06 | 62.50 | 0 | 225 |
| maze512-32-9_16_1024 | 132.77 | 122.00 | 3 | 277 |

### eps=0.01

| Map | Mean | Median | Min | Max |
|-----|------|--------|-----|-----|
| 64room_000_16_1024 | 62.45 | 64.50 | 0 | 149 |
| FireWalker_12_1024 | 36.37 | 43.50 | 0 | 97 |
| maze512-32-9_16_1024 | 48.30 | 49.50 | 3 | 107 |

### eps=0.05

| Map | Mean | Median | Min | Max |
|-----|------|--------|-----|-----|
| 64room_000_16_1024 | 18.53 | 19.00 | 0 | 40 |
| FireWalker_12_1024 | 11.23 | 12.00 | 0 | 30 |
| maze512-32-9_16_1024 | 13.17 | 14.50 | 2 | 28 |

### eps=0.10

| Map | Mean | Median | Min | Max |
|-----|------|--------|-----|-----|
| 64room_000_16_1024 | 10.58 | 11.00 | 0 | 22 |
| FireWalker_12_1024 | 6.50 | 7.00 | 0 | 19 |
| maze512-32-9_16_1024 | 7.39 | 8.00 | 2 | 15 |

Note: Queries with min=0 indicate disconnected source/target nodes.

Algorithm: Results generated using NAMOA*dr.

## Source

Maps taken from the GUARDS benchmark for weighted grid-based pathfinding:

> Harabor, D., Moghadam, S., & Stuckey, P. J. (2024). *Guards: Benchmarks for Weighted Grid-Based Pathfinding*. Journal of Experimental Algorithmics.

Repository: https://github.com/Sajjad-moghadam/Guards/tree/main

Each map encodes how many guards can see each cell using the Sturtevant `.map` format.

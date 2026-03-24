# DIMACS Extended Road Network Benchmark

Multi-objective shortest path benchmark based on DIMACS road networks extended with 5 objectives for real-world routing problems.

**Inspired by:** The 5-objective combination used in Ahmadi et al. (2024), "Exact Multi-objective Path Finding with Negative Weights," ICAPS 2024 (graph instances and objective costs were not made publicly available).

## Structure

```
DIMACS-extended/
├── maps/
│   ├── NY/          # New York road network (5 objectives)
│   └── FLA/         # Florida road network (5 objectives)
├── queries/
│   ├── NY/          # Query pairs for New York
│   └── FLA/         # Query pairs for Florida
└── pareto_fronts/
    ├── NY/          # Optimal solutions for NY queries
    └── FLA/         # Optimal solutions for FLA queries
```

## Data Description

### Maps

Road network graphs with 3, 4, or 5 objectives, extending the DIMACS NY and FLA graphs with additional objectives derived from elevation data, graph structure, and uniform costs.

**⚠️ Important:** Map files are NOT included in this repository. You must:
1. Download base DIMACS files (distance, travel time, coordinates) from http://www.dis.uniroma1.it/challenge9/
2. Run the generator script to compute additional objectives (elevation, avg_degree, hop_count)
3. Move generated files to the maps directories

See `generator/README.md` for complete instructions.

**Available Networks:**

| Map | Nodes | Arcs | Region |
|-----|-------|------|--------|
| NY  | 264,346 | 733,846 | New York |
| FLA | 1,070,376 | 2,712,798 | Florida |

**Objectives (must be loaded in this order):**

1. `{MAP}_distance.gr` — Distance (meters)
2. `{MAP}_travel_time.gr` — Travel time (seconds)
3. `{MAP}_elevation.gr` — Elevation difference (meters): `|elevation(target) - elevation(source)|` from SRTM data (~90m resolution)
4. `{MAP}_avg_degree.gr` — Average node degree: `floor((degree(source) + degree(target)) / 2)` — proxy for traffic density
5. `{MAP}_hop_count.gr` — Hop count: constant 1 per edge

**Properties:**
- All objectives are non-negative with no negative cycles
- Directed graph (most roads appear as bidirectional pairs)
- Strongly connected (DIMACS preprocessing guarantees reachability)
- Integer costs, 1-indexed nodes
- Variants: 3-obj (objectives 1–3), 4-obj (1–4), 5-obj (1–5)

**Objective correlation (NY graph):**

| Pair | Correlation | Category |
|------|-------------|----------|
| distance–travel_time | 0.9636 | Strong Positive |
| distance–elevation | 0.3820 | Moderate Positive |
| elevation–travel_time | 0.3827 | Moderate Positive |
| avg_degree–distance | 0.0054 | Weak/None |
| avg_degree–travel_time | 0.0212 | Weak/None |
| avg_degree–elevation | −0.0726 | Weak/None |
| hop_count–* | 0.0000 | None |

**File formats:** See [FORMATS.md](../../../FORMATS.md) for graph, query, and Pareto front file specifications.

### Queries

- 100 random source-target pairs × 4 epsilon values = 400 queries per variant
- All variants use the same 100 pairs (seed 42), enabling direct comparison across k

### Pareto Fronts

Objective order: distance, travel_time, elevation, avg_degree, hop_count

**Pareto front statistics (NY graph):**

#### 3 Objectives (distance + travel_time + elevation)

| eps | Mean | Median | Min | Max |
|-----|------|--------|-----|-----|
| 0.00 | 2294.50 | 2224.50 | 14 | 8909 |
| 0.01 | 153.12 | 121.00 | 10 | 978 |
| 0.05 | 17.69 | 15.00 | 3 | 77 |
| 0.10 | 7.33 | 6.00 | 1 | 25 |

#### 4 Objectives (+ avg_degree)

| eps | Mean | Median | Min | Max |
|-----|------|--------|-----|-----|
| 0.00 | 2783.13 | 2558.00 | 24 | 8025 |
| 0.01 | 177.08 | 100.00 | 11 | 998 |
| 0.05 | 15.67 | 9.00 | 2 | 67 |
| 0.10 | 6.32 | 4.00 | 1 | 27 |

#### 5 Objectives (+ hop_count)

| eps | Mean | Median | Min | Max |
|-----|------|--------|-----|-----|
| 0.00 | 2865.47 | 2619.00 | 24 | 8705 |
| 0.01 | 191.92 | 102.00 | 10 | 1522 |
| 0.05 | 15.05 | 9.00 | 2 | 67 |
| 0.10 | 5.76 | 4.00 | 1 | 21 |

Adding the elevation objective (vs. 2-obj DIMACS) dramatically increases exact Pareto front sizes (~15×). The 4th and 5th objectives contribute more modestly due to their low correlation with the others.

Algorithm: Results generated using NAMOA*dr.

## Source

Based on the 9th DIMACS Implementation Challenge road networks with additional objectives computed from:
- Original DIMACS Challenge graphs (distance, travel time)
- SRTM elevation data via srtm.py Python library
- Graph topology analysis (degree computation)
- Uniform edge costs (hop count)

References:
- DIMACS 9th Challenge: http://www.dis.uniroma1.it/challenge9/

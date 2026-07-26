# DIMACS Extended Road Network Benchmark

Multi-objective shortest path benchmark based on DIMACS road networks extended with 5 objectives for real-world routing problems.

**Inspired by:** The 5-objective combination used in Ahmadi et al. (2024), "Exact Multi-objective Path Finding with Negative Weights," ICAPS 2024 (graph instances and objective costs were not made publicly available).

## Structure

```
DIMACS-extended/
├── maps/
│   ├── NY_3obj/     # New York road network (3 objectives)
│   ├── NY_4obj/     # New York road network (4 objectives)
│   └── NY_5obj/     # New York road network (5 objectives)
├── query_data/
│   ├── NY_3obj/     # Query pairs + solver stats (3-objective variant)
│   ├── NY_4obj/     # Query pairs + solver stats (4-objective variant)
│   └── NY_5obj/     # Query pairs + solver stats (5-objective variant)
└── pareto_fronts/
    ├── NY_3obj/     # Reference solutions (3-objective variant)
    ├── NY_4obj/     # Reference solutions (4-objective variant)
    └── NY_5obj/     # Reference solutions (5-objective variant)
```

## Data Description

### Maps

Road network graphs with 3, 4, or 5 objectives, extending the DIMACS NY and FLA graphs with additional objectives derived from elevation data, graph structure, and uniform costs.

**⚠️ Important:** The base `distance`/`travel_time` files (derived from the DIMACS Challenge dataset) are NOT included, matching the base `DIMACS` benchmark's licensing restriction. The additional objectives computed by this suite — `elevation`, `avg_degree`, `hop_count` — are original derived data and ARE already included in each variant's `maps/` directory.

To obtain the two missing base files yourself:
1. Download base DIMACS files (distance, travel time, coordinates) from http://www.dis.uniroma1.it/challenge9/
2. Run the generator script to (re)compute the additional objectives, or reuse the ones already in this repository
3. Move all five files to the same `maps/NY_{k}obj/` directory

See `generator/README.md` for complete instructions.

**Available Networks:**

All three variants are built on the same New York road network (264,346 nodes, 733,846 arcs); they differ only in how many of the five objectives below are included.

| Variant | Objectives included |
|---------|---------------------|
| NY_3obj | distance, travel_time, elevation |
| NY_4obj | + avg_degree |
| NY_5obj | + hop_count |

**Objectives (must be loaded in this order):**

1. `{MAP}_distance.gr` — Distance (meters)
2. `{MAP}_travel_time.gr` — Travel time (seconds)
3. `{MAP}_elevation.gr` — Elevation difference (meters): `|elevation(target) - elevation(source)|` from SRTM data (~90m resolution)
4. `{MAP}_avg_degree.gr` — Average endpoint outdegree: `floor((outdegree(source) + outdegree(target)) / 2)` — proxy for traffic density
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

- 100 fixed source-target pairs per variant, sampled uniformly at random
- All three variants evaluate the same 100 pairs (the base `DIMACS-NY_2` query set), enabling direct comparison across objective count

### Pareto Fronts

Objective order: distance, travel_time, elevation, avg_degree, hop_count

Exact ($\varepsilon = 0$) Pareto-front statistics, computed with NWMOA* under a 24-hour per-query timeout (see [FORMATS.md](../../../FORMATS.md#algorithm)). Statistics below are computed over completed queries only; `NY_4obj` and `NY_5obj` have queries that reached the timeout, listed in their `*_solver_stats.csv` with `status=timeout` and no published front (see [FORMATS.md](../../../FORMATS.md#pareto-front-files)).

| Variant | Completed / Total | Mean | Median | Min | Max |
|---------|--------------------|------|--------|-----|-----|
| NY_3obj | 100 / 100 | 32,509.71 | 9,291.00 | 14 | 352,448 |
| NY_4obj | 69 / 100 | 167,685.20 | 47,458.00 | 24 | 1,226,887 |
| NY_5obj | 60 / 100 | 212,459.73 | 69,567.00 | 24 | 1,695,842 |

Adding the elevation objective (vs. 2-obj DIMACS) dramatically increases exact Pareto front sizes. The near-independence of avg_degree and hop_count from the other objectives (see correlation table above) drives both the further growth in front size and the rising timeout rate across NY_4obj and NY_5obj.

## Source

Based on the 9th DIMACS Implementation Challenge road networks with additional objectives computed from:
- Original DIMACS Challenge graphs (distance, travel time)
- SRTM elevation data via srtm.py Python library
- Graph topology analysis (outdegree computation)
- Uniform edge costs (hop count)

References:
- DIMACS 9th Challenge: http://www.dis.uniroma1.it/challenge9/

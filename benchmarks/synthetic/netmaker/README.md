# NetMaker Benchmark

Multi-objective shortest path benchmark based on synthetically generated directed graphs with a structured 3-interval cost model.

## Structure

```
netmaker/
├── maps/
│   ├── netmaker_10k/                   # 10,000-node graphs
│   ├── netmaker_20k/                   # 20,000-node graphs
│   └── netmaker_30k/                   # 30,000-node graphs
├── queries/
│   ├── netmaker_10k/                   # Query pairs for 10k graphs
│   ├── netmaker_20k/                   # Query pairs for 20k graphs
│   └── netmaker_30k/                   # Query pairs for 30k graphs
└── pareto_fronts/
    ├── netmaker_10k/                   # Optimal solutions for 10k queries
    ├── netmaker_20k/                   # Optimal solutions for 20k queries
    └── netmaker_30k/                   # Optimal solutions for 30k queries
```

## Data Description

### Maps

Directed graphs generated using the NetMaker construction method.

**Note:** Map files must be generated using the generator script. See `generator/README.md` for instructions.

**Graph Instances:**
- 12 graphs total across 3 size groups × 2 I_vertex configurations (G01, G02 per config)
- Size groups: netM-10 (10k nodes), netM-20 (20k), netM-30 (30k)
- Parameters: amin=1, amax=10, I_vertex ∈ {20, 50}
- 3 objectives per graph (separate `.gr` file per objective)

| Size Group | Nodes | Graphs | Avg Edges | Avg Out-Degree |
|------------|-------|--------|-----------|----------------|
| netM-10 | 10,000 | G01, G02 (×2 I_vertex) | ~59,900 | ~6.0 |
| netM-20 | 20,000 | G01, G02 (×2 I_vertex) | ~119,900 | ~6.0 |
| netM-30 | 30,000 | G01, G02 (×2 I_vertex) | ~179,700 | ~6.0 |

**Graph Construction:**
- Uniformly random permutation defining a directed Hamiltonian cycle (connectivity backbone, ensures strong connectivity)
- Additional locality edges: target out-degree sampled uniformly from {amin+1, ..., amax} per node, restricted to a locality window of size I_vertex in node-ID space (not along the cycle)

**Cost Model (Two-Tier):**
- Cycle edges: structured 3-interval assignment — each arc gets one cost from each of [1,333], [334,666], [667,1000], with the interval-to-objective mapping randomly permuted per arc
- Additional edges: 3 independent uniform random costs from [1, 99] per objective

**Objective Correlation:**
- Hamiltonian-cycle edges: moderate negative correlation (ρ ≈ -0.44 on average between objective pairs)
- Additional locality edges: negligible correlation (ρ ≈ 0)

**File Naming:**
- `netM-{N}_{amin}amin_{amax}amax_{I}i_{G}_cost{Y}.gr` — size group N, I_vertex I, graph instance G, objective Y

**File formats:** See [FORMATS.md](../../../FORMATS.md) for graph, query, and Pareto front file specifications.

### Queries

- **Per size group:** 4 graphs × 50 query pairs × 4 epsilon values = 800 queries
- **Total:** 3 size groups × 800 = 2,400 queries
- Query CSV includes additional `graph` field to identify which graph instance
- Sources sampled from first 10% of node IDs, targets from last 10%

### Pareto Fronts

**Pareto Front Size Statistics**

Results from NAMOA*dr across all epsilon values, 200 queries per size group (4 graphs × 50 queries):

**eps = 0.00 (Exact Pareto Fronts):**

| Size Group | Mean | Median | Min | Max |
|------------|------|--------|-----|-----|
| netM-10    | 326.1 | 252.5 | 36 | 1343 |
| netM-20    | 423.8 | 368.5 | 67 | 1276 |
| netM-30    | 484.6 | 417.5 | 101 | 1423 |

**eps = 0.01:**

| Size Group | Mean | Median | Min | Max |
|------------|------|--------|-----|-----|
| netM-10    | 200.7 | 170.0 | 24 | 614 |
| netM-20    | 249.1 | 231.5 | 45 | 671 |
| netM-30    | 276.5 | 247.0 | 59 | 667 |

**eps = 0.05:**

| Size Group | Mean | Median | Min | Max |
|------------|------|--------|-----|-----|
| netM-10    | 67.3 | 63.5 | 14 | 163 |
| netM-20    | 76.8 | 74.0 | 19 | 166 |
| netM-30    | 82.6 | 79.5 | 23 | 160 |

**eps = 0.10:**

| Size Group | Mean | Median | Min | Max |
|------------|------|--------|-----|-----|
| netM-10    | 34.5 | 33.0 | 9 | 71 |
| netM-20    | 38.1 | 37.0 | 11 | 75 |
| netM-30    | 40.4 | 40.0 | 12 | 77 |

Algorithm: Results generated using NAMOA*dr.

## Source

Graphs generated synthetically using a generator inspired by the **NetMaker** benchmark, originally introduced by:

> Raith, A. (2009). *Speed-up techniques for solving bi-objective shortest path problems*. University of Auckland, Department of Engineering Science, Technical Report 648.

NetMaker has since become a standard benchmark in the multiobjective shortest path community, used in works such as:

> Maristany de las Casas, P., Borndörfer, R., Kruk, S., Sedeno-Noda, A. (2023). **Targeted Multiobjective Dijkstra Algorithm**. *Networks*, 82(4), 465–483. https://doi.org/10.1002/net.22174

The graphs follow the same construction concept (random directed graphs with a Hamiltonian cycle backbone, bounded-skip additional arcs, and multi-dimensional arc costs), using a structured 3-interval cost model. 

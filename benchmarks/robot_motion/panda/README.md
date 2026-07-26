# Panda Robot Motion Planning Benchmark

Multi-objective motion planning benchmark for the Franka Emika Panda 7-DOF robot arm using RRG (Rapidly-exploring Random Graph) roadmaps.

## Structure

```
panda/
├── maps/
│   ├── panda-RRG_2/       # 2-objective roadmap (20,000 nodes)
│   │   ├── graph_c1.gr
│   │   ├── graph_c2.gr
│   │   └── nodes.txt      # Node configurations (joint angles)
│   └── panda-RRG_8/       # 8-objective roadmap (1,000 nodes)
│       ├── graph_c1.gr ... graph_c8.gr
│       └── nodes.txt      # Node configurations (joint angles)
├── query_data/
│   ├── panda-RRG_2/       # Query pairs + solver stats for 2-objective instance
│   └── panda-RRG_8/       # Query pairs + solver stats for 8-objective instance
├── pareto_fronts/
│   ├── panda-RRG_2/       # Optimal solutions for 2-objective queries
│   └── panda-RRG_8/       # Optimal solutions for 8-objective queries
└── generator/             # Code to reproduce benchmarks from scratch
    └── (see generator/README.md)
```

## Data Description

### Maps

Motion planning graphs generated using RRG (Rapidly-exploring Random Graph) for the Franka Emika Panda 7-DOF collaborative robot arm.

**Graph Instances:**

| Instance | Nodes | Arcs | Objectives | Description |
|----------|-------|------|------------|-------------|
| panda-RRG_2 | 20,000 | 364,770 | 2 | Joint-space path length vs. aggregated clearance |
| panda-RRG_8 | 1,000 | 10,260 | 8 | Joint-space path length + per-link clearance (7 links) |

**Graph Construction:**
- Algorithm: RRG (Rapidly-exploring Random Graph) with incremental sampling and rewiring
- Connection radius: r = 1.5 (shrinking radius based on node count)
- Seed: 222 (reproducible generation)
- Workspace: tabletop_v4 scene (low table, overhead shelf, vertical pillars)
- Sampling: Task-space IK sampler targeting manipulation poses
- Connectivity: 100% (all nodes connected, guaranteed by RRG)

**Objectives:**

#### 2-Objective Instance (panda-RRG_2)

1. `graph_c1.gr` — Joint-space path length: L2 norm sum along path in 7D joint space
2. `graph_c2.gr` — Aggregated clearance cost: CHOMP potential integrated over path, using minimum clearance across all 7 links

#### 8-Objective Instance (panda-RRG_8)

1. `graph_c1.gr` — Joint-space path length: L2 norm sum along path
2. `graph_c2.gr` — Link 1 (shoulder) clearance cost
3. `graph_c3.gr` — Link 2 (shoulder) clearance cost
4. `graph_c4.gr` — Link 3 (elbow) clearance cost
5. `graph_c5.gr` — Link 4 (elbow) clearance cost
6. `graph_c6.gr` — Link 5 (wrist) clearance cost
7. `graph_c7.gr` — Link 6 (wrist) clearance cost
8. `graph_c8.gr` — Link 7 (wrist) clearance cost

**CHOMP Clearance Cost:**

Edge costs integrate the CHOMP potential function along densely interpolated paths (step size: 0.1 rad):

```
U(d) = { 0                    if d ≥ δ
       { 1/(2δ) · (d - δ)²    if 0 < d < δ
```

where `d` is clearance (minimum distance to obstacles) and `δ` is influence distance (0.1 m).

For the 2-objective variant, clearance is the minimum across all 7 links. For the 8-objective variant, each link has a separate clearance objective, enabling fine-grained trade-offs between different parts of the robot.

**Properties:**
- Directed graph (edges may have asymmetric costs due to collision checking)
- Fully connected (RRG guarantees single component)
- Integer edge costs: All objective values scaled by 1,000,000 for DIMACS .gr format compatibility
- Integer costs, 1-indexed nodes (DIMACS format requirement)
- Non-negative costs (all objectives minimization)
- panda-RRG_8 only: links 1 and 2 (c2, c3), closest to the robot base, remain consistently far from obstacles in this scene, so their clearance cost is exactly zero on every edge. These objectives are retained for structural consistency across the manipulator's links rather than dropped.

**Objective correlation:**

| Instance | Objectives | c1-c2 Correlation | Category |
|----------|------------|-------------------|----------|
| panda-RRG_2 | 2 | 0.38 | Moderate Positive |
| panda-RRG_8 | 8 | varies (see note) | Mixed |

**Note (8-objective):** Most of the 28 objective pairs exhibit weak correlation ($|\rho| < 0.3$). Links 1 and 2 (c2, c3), the closest to the robot base, remain consistently far from obstacles in this scene and so have zero clearance cost on every edge (see Properties below) — they are consequently uncorrelated (0.0) with every other objective. Path length (c1) shows weak correlation with the remaining link clearances (0.00–0.22, strongest with c6). The two largest observed correlations are between spatially adjacent links: 0.48 (c4-c5) and 0.46 (c5-c6). This creates rich 8-dimensional Pareto fronts suitable for many-objective optimization research.

**File formats:** See [FORMATS.md](../../../FORMATS.md) for graph, query, and Pareto front file specifications.

**Node Configurations:**

Each instance includes a `nodes.txt` file containing the 7-DOF joint angle configuration for each node in the roadmap (space-separated values with header):
- `node_id`: Node index (0-indexed in nodes.txt, but 1-indexed in .gr files)
- `q0-q6`: Joint angles in radians for the 7 joints of the Panda robot arm
- Joint limits: Varies by joint, typically [-2.8973, 2.8973] rad for most joints
- All configurations are collision-free in the tabletop_v4 scene

### Queries

- 100 fixed source-target pairs per instance, sampled uniformly at random
- panda-RRG_2: all 100 queries completed within the 24-hour reference-solution timeout (guaranteed connectivity by RRG means no disconnected pairs)
- panda-RRG_8: 91 of 100 queries completed; the remaining 9 reached the timeout and are recorded with `status=timeout` and no published front (see [FORMATS.md](../../../FORMATS.md#pareto-front-files))

### Pareto Fronts

**Note:** All cost values are scaled by 1,000,000 for DIMACS integer format compatibility.

Exact ($\varepsilon = 0$) Pareto-front statistics, computed with NWMOA* under a 24-hour per-query timeout (see [FORMATS.md](../../../FORMATS.md#algorithm)). Statistics below are computed over completed queries only.

| Instance | Completed / Total | Mean | Median | Min | Max |
|----------|--------------------|------|--------|-----|-----|
| panda-RRG_2 (20,000 nodes) | 100 / 100 | 64.71 | 50.50 | 2 | 258 |
| panda-RRG_8 (1,000 nodes) | 91 / 100 | 165,743.87 | 107,825.00 | 30 | 1,161,690 |

The moderate positive correlation (0.38) between path length and clearance cost keeps panda-RRG_2's exact Pareto fronts relatively modest. The 8-objective formulation, by contrast, creates extremely large Pareto fronts and a substantial timeout rate, making panda-RRG_8 a challenging benchmark for many-objective optimization algorithms like NSGA-III, MOEA/D, and similar methods.


## Source

**Robot Model:** Franka Emika Panda 7-DOF collaborative robot arm
- Model source: example-robot-data package (Pinocchio library)
- Forward kinematics and collision checking via Pinocchio + HPP-FCL
- 7 degrees of freedom (joints q1–q7)

**Scene:** Custom tabletop manipulation environment (tabletop_v4)
- Low table (z = 0.10 m) with 6 objects of varied heights
- Overhead shelf (z = 0.70 m) with 5 supporting vertical pillars
- Center-front pillar creates left/right workspace division
- Task-space sampling targets realistic end-effector poses (z = 0.15–0.50 m)

**Graph Construction:**
- RRG (Rapidly-exploring Random Graph) algorithm with incremental sampling and rewiring
- Karaman, S., & Frazzoli, E. (2011). "Sampling-based Algorithms for Optimal Motion Planning," International Journal of Robotics Research, 30(7), 846–894.
- Connection radius: r = 1.5 × (log(n)/n)^(1/d)
- Ensures asymptotic optimality and probabilistic completeness
- Guarantees single connected component (unlike PRM)

**Clearance Cost Function:**
- Based on CHOMP (Covariant Hamiltonian Optimization for Motion Planning)
- M. Zucker et al., "CHOMP: Covariant Hamiltonian optimization for motion planning," IJRR 2013
- Two variants: aggregated (2-objective) and per-link (8-objective)

---

## Reproducing the Benchmark

The `generator/` directory contains all code needed to regenerate these benchmarks from scratch.

**Quick start:**
```bash
cd generator/
conda create -n panda_bench python=3.10
conda activate panda_bench
conda install -c conda-forge pinocchio example-robot-data
pip install -r requirements.txt

# Generate 2-objective benchmark (20,000 nodes)
python build_benchmark.py --algo rrg --scene tabletop_v4 --N 20000 --r 1.5 --seed 222 \
    --epsilon 0.1 --dq_step 0.1 --n_queries 0 --n_jobs -1 --output_dir ../maps/panda-RRG_2

# Generate 8-objective benchmark (1,000 nodes)
python build_benchmark.py --algo rrg --scene tabletop_v4 --N 1000 --r 1.5 --seed 222 \
    --epsilon 0.1 --dq_step 0.1 --n_queries 0 --n_jobs -1 --multi_objective --output_dir ../maps/panda-RRG_8
```

**Note:** Query pairs were sampled randomly and are provided in the benchmark.

See `generator/README.md` for detailed instructions, parameter explanations, and algorithm documentation.

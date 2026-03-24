# Panda Benchmark Generator

Code to reproduce the Panda robot motion planning benchmarks from scratch using the RRG algorithm.

## Setup

**Dependencies:**
- `pinocchio` ≥ 3.0 — Robot kinematics and collision checking
- `example-robot-data` — Panda robot URDF model
- `hppfcl` — Collision geometry (installed with pinocchio)
- Python packages: `numpy`, `scipy`, `networkx`, `tqdm`, `joblib`, `matplotlib`

**Installation:**
```bash
conda create -n panda_bench python=3.10
conda activate panda_bench
conda install -c conda-forge pinocchio example-robot-data
pip install -r requirements.txt
```

## Reproducing the Benchmarks

### panda-RRG_2 (2-objective, 20,000 nodes)

```bash
python build_benchmark.py \
    --algo rrg \
    --scene tabletop_v4 \
    --N 20000 \
    --r 1.5 \
    --seed 222 \
    --epsilon 0.1 \
    --dq_step 0.1 \
    --n_queries 0 \
    --n_jobs -1 \
    --output_dir ../maps/panda-RRG_2
```

**Outputs:** `graph_c1.gr`, `graph_c2.gr`, `nodes.txt`

### panda-RRG_8 (8-objective, 1,000 nodes)

```bash
python build_benchmark.py \
    --algo rrg \
    --scene tabletop_v4 \
    --N 1000 \
    --r 1.5 \
    --seed 222 \
    --epsilon 0.1 \
    --dq_step 0.1 \
    --n_queries 0 \
    --n_jobs -1 \
    --multi_objective \
    --output_dir ../maps/panda-RRG_8
```

**Outputs:** `graph_c1.gr` to `graph_c8.gr`, `nodes.txt`

**Note:** Query pairs in the benchmark were sampled randomly and are provided as-is. Use `--n_queries 0` to skip query generation.

## Key Parameters

- `--N`: Number of collision-free nodes to sample
- `--r`: Connection radius in joint space (radians)
- `--seed`: Random seed for reproducibility
- `--epsilon`: CHOMP influence distance (meters)
- `--dq_step`: Interpolation step for collision checking (radians)
- `--multi_objective`: Use per-link clearance (8 objectives) instead of aggregated (2 objectives)
- `--n_jobs -1`: Use all CPU cores

## References

- **RRG algorithm:** Karaman & Frazzoli (IJRR 2011)
- **Robot model:** Franka Panda via `example-robot-data`

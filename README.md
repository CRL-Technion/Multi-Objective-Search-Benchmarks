# Bridging the Evaluation Gap: Standardized Benchmarks for Multi-Objective Search

[![License: CC BY-ND 4.0](https://img.shields.io/badge/License-CC%20BY--ND%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by-nd/4.0/)

This repository contains the benchmark suite described in:

> **Bridging the Evaluation Gap: Standardized Benchmarks for Multi-Objective Search**

The suite provides a unified framework for evaluating multi-objective search algorithms across diverse problem domains. All benchmarks include fixed graph instances, standardized query sets, and reference Pareto-optimal solutions for exact and ε-approximate evaluation.

---

## What's Included

**Four benchmark families** spanning diverse graph structures and objective interactions:

### Road Networks
- **DIMACS** — NY and FLA road networks (2 objectives: distance, travel time)
- **DIMACS-Extended** — NY network with 3–5 objectives (adds elevation, degree, hop count)
- **GER10** — German road network (10 objectives: distance, time, ascent, road types, costs, etc.)

### Synthetic Graphs
- **Random-Cost Grid** — 49 grids per variant (2–4 objectives, independent random costs)
- **NetMaker** — 12 synthetic graphs, 10k–30k nodes (3 objectives, structured costs)

### Game-Based Grids
- **Guards** — FireWalker, 64room, maze512 maps (2 objectives: path length, guard exposure)

### Robot Motion Planning
- **Panda** — Franka Panda 7-DoF manipulator roadmaps (2 or 8 objectives: path length + clearance)

**Total:** 17 benchmark variants covering 2–10 objectives, with instance sizes ranging from 1K to 1M nodes.

---

## Repository Structure

```
benchmarks/
├── road/
│   ├── DIMACS/          # Road networks (NY, FLA)
│   ├── DIMACS-extended/ # Extended NY (3/4/5 objectives)
│   └── ger10/           # German network (10 objectives)
├── synthetic/
│   ├── random_cost_grid/ # Grid graphs (2/3/4 objectives)
│   └── netmaker/         # Synthetic graphs (3 objectives)
├── games/
│   └── Guards/           # Game maps (2 objectives)
└── robot_motion/
    └── panda/            # Manipulation roadmaps (2/8 objectives)
```

Each benchmark directory contains:
- `README.md` — Complete documentation (objectives, formats, statistics, sources)
- `maps/` — Graph files
- `queries/` — Query sets (CSV format)
- `pareto_fronts/` — Reference Pareto-optimal solutions
- `generator/` — Scripts and instructions to regenerate graph files

---

## Using the Benchmarks

1. **Browse** the `benchmarks/` directory to find your domain of interest
2. **Read** `FORMATS.md` for file format specifications and loading examples
3. **Read** each benchmark's `README.md` for detailed specifications:
   - Objective definitions and ordering
   - Graph properties and statistics
   - Correlation analysis
   - Source attribution

**Query sets:** Each benchmark provides fixed start-goal queries evaluated at ε ∈ {0.0, 0.01, 0.05, 0.1}
- Road networks, Games, Panda: 100 queries per instance
- Random-Cost Grids: 1 query per grid (49 grids per variant)
- NetMaker: 50 queries per graph (12 graphs total)

**Reference solutions:** Computed using NAMOA*dr from the [A*pex codebase](https://github.com/HanZhang39/A-pex)

All benchmarks use non-negative additive edge costs compatible with classical multi-objective shortest-path formulations.

---

## Reproducing Benchmarks

Each benchmark includes a `generator/` directory with scripts and instructions to regenerate the graph files from source data:

- **DIMACS:** Download instructions for original DIMACS Challenge files
- **DIMACS-Extended:** Python script to compute additional objectives (elevation, degree, hop count)
- **GER10:** Scripts to convert and extract subgraphs from German road network
- **Random-Cost Grid:** Python script to generate all 49 grid instances
- **NetMaker:** Python script to generate synthetic directed graphs
- **Guards:** Python script to convert GUARDS maps to multi-objective format
- **Panda:** Complete RRG roadmap generator with motion planning primitives

See each benchmark's `generator/README.md` for detailed instructions, dependencies, and usage examples.

**Note:** Graph files for some benchmarks (DIMACS, DIMACS-Extended, GER10) are not included in this repository due to size or licensing. Use the generator scripts to obtain them.

---

## Citation

```bibtex
@article{peer2026benchmark,
  title={Bridging the Evaluation Gap: Standardized Benchmarks for Multi-Objective Search},
  author={Peer, Hadar and Hernandez, Carlos and Koenig, Sven and Felner, Ariel and Salzman, Oren},
  journal={arXiv preprint arXiv:2603.24084},
  year={2026}
}
```

---

## License & Usage

This benchmark suite is licensed under [CC BY-ND 4.0](https://creativecommons.org/licenses/by-nd/4.0/).

**You are free to:**
- ✅ Use the benchmarks in your research
- ✅ Share and redistribute the benchmarks
- ✅ Use for commercial research

**Requirements:**
- 📝 **You MUST cite the paper** when using these benchmarks (see Citation section above)
- 🚫 You may NOT modify the benchmark files or create derivative works

See [LICENSE](LICENSE) for full terms.

---

## Sources & Licensing

- **DIMACS / DIMACS-Extended:** [9th DIMACS Implementation Challenge](http://www.dis.uniroma1.it/challenge9/)
- **GER10:** OpenStreetMap (ODbL) + SRTM elevation data (Funke et al. 2017)
- **Random-Cost Grid / NetMaker:** Synthetic (generated)
- **Guards:** GUARDS benchmark (Harabor et al. 2024)
- **Panda:** Generated RRG roadmaps

See individual benchmark READMEs for detailed attribution and licensing information.

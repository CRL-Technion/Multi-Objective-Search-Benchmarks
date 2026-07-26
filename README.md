# Bridging the Evaluation Gap: Standardized Benchmarks for Multi-Objective Search

[![License: CC BY 4.0](https://img.shields.io/badge/License-CC%20BY%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)

This repository contains the benchmark suite described in:

> **Bridging the Evaluation Gap: Standardized Benchmarks for Multi-Objective Search**

The suite provides a unified framework for evaluating multi-objective search algorithms across diverse problem domains. All benchmarks include fixed graph instances, standardized query sets, and reference exact ($\varepsilon = 0$) Pareto-optimal solution sets. Approximate ($\varepsilon > 0$) solution sets are not published as separate artifacts (see [Using the Benchmarks](#using-the-benchmarks) below) but can be reproduced against the fixed queries and graphs published here.

---

## What's Included

**Four benchmark families** spanning diverse graph structures and objective interactions:

### Road Networks
- **DIMACS** — NY and FLA road networks (2 objectives: distance, travel time)
- **DIMACS-Extended** — NY network with 3–5 objectives (adds elevation, endpoint outdegree, hop count)
- **GER10** — German road network (10 objectives: distance, time, ascent, road types, costs, etc.)

### Synthetic Graphs
- **Random-Cost Grid** — 49 grids per variant (2–3 objectives, independent random costs)
- **NetMaker** — 12 synthetic graphs, 10k–30k nodes (3 objectives, structured costs)

### Game-Based Grids
- **Guards** — 12 maps (2 objectives: path length, guard exposure): `64room_000_16_1024`, `AR0300SR_16_2048`, `DarkContinent_16_2048`, `FireWalker_12_1024`, `IceMountain_16_2048`, `London_1_1024_32_2048`, `Sydney_2_1024_32_2048`, `dragonfire_16_2048`, `maze512-32-9_16_1024`, `orz100d_12_2048`, `random512-20-1_16_2048`, `random512-40-5_16_2048`

### Robot Motion Planning
- **Panda** — Franka Panda 7-DoF manipulator roadmaps (2 or 8 objectives: path length + clearance)

**Total:** 25 benchmark variants covering 2–10 objectives, with instance sizes ranging from 1K to 1M nodes.

---

## Repository Structure

```
benchmarks/
├── road/
│   ├── DIMACS/          # Road networks (NY, FLA)
│   ├── DIMACS-extended/ # Extended NY (3/4/5 objectives)
│   └── ger10/           # German network (10 objectives)
├── synthetic/
│   ├── random_cost_grid/ # Grid graphs (2/3 objectives)
│   └── netmaker/         # Synthetic graphs (3 objectives)
├── games/
│   └── Guards/           # Game maps (2 objectives, 12 maps)
└── robot_motion/
    └── panda/            # Manipulation roadmaps (2/8 objectives)
```

Each benchmark directory contains:
- `README.md` — Complete documentation (objectives, formats, statistics, sources)
- `maps/` — Graph files
- `query_data/` — Query sets and solver statistics (CSV format)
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

**Query sets:** Each benchmark provides a fixed set of standardized start-goal queries
- Road networks, Games, Panda: 100 queries per instance
- Random-Cost Grids: 1 query per grid (49 grids per variant)
- NetMaker: 50 queries per graph (12 graphs total)

**Reference solutions:** Each query's exact ($\varepsilon = 0$) Pareto-optimal solution set is computed using **NWMOA\*** ([bitbucket.org/s-ahmadi/multiobj](https://bitbucket.org/s-ahmadi/multiobj)) and cross-validated against an independent implementation, **LTMOA\*** ([github.com/HanZhang39/MultiObjectiveSearch](https://github.com/HanZhang39/MultiObjectiveSearch)), under a 24-hour per-query timeout. Queries that do not complete within the timeout are recorded as `status=timeout` in each instance's `*_solver_stats.csv` (see [FORMATS.md](FORMATS.md)) and have no published Pareto front, rather than an unverified partial result. Approximate ($\varepsilon > 0$) solution sets are not published here; they can be reproduced with **A\*pex** ([github.com/HanZhang39/A-pex](https://github.com/HanZhang39/A-pex)) against the fixed queries and graphs in this repository.

All benchmarks use non-negative additive edge costs compatible with classical multi-objective shortest-path formulations.

---

## Reproducing Benchmarks

Each benchmark includes a `generator/` directory with scripts and instructions to regenerate the graph files from source data:

- **DIMACS:** Download instructions for original DIMACS Challenge files
- **DIMACS-Extended:** Python script to compute additional objectives (elevation, endpoint outdegree, hop count)
- **GER10:** Scripts to convert and extract subgraphs from German road network
- **Random-Cost Grid:** Python script to generate all 49 grid instances
- **NetMaker:** Python script to generate synthetic directed graphs
- **Guards:** Python script to convert GUARDS maps to multi-objective format
- **Panda:** Complete RRG roadmap generator with motion planning primitives

See each benchmark's `generator/README.md` for detailed instructions, dependencies, and usage examples.

**Note on raw graph files:** A few graph files are not included directly, for two distinct reasons — use the generator scripts to obtain them from the source instead.

*Licensing (DIMACS Challenge terms don't permit redistribution):*
- **DIMACS:** No graph files included; download the base DIMACS Challenge files yourself (see `generator/README.md`).
- **DIMACS-Extended:** The base `distance`/`travel_time` files (derived from DIMACS) are likewise not included and must be downloaded; the additional objectives computed by this suite (`elevation`, `avg_degree`, `hop_count`) are original derived data and are included.
- **GER10:** Fully included. Its source data (OpenStreetMap, SRTM) carries different licensing terms that permit redistribution.

*Platform size limit (GitHub's 100MB per-file cap, not a licensing issue):*
- **Guards:** 10 of 12 maps are included; `London_1_1024_32_2048` and `Sydney_2_1024_32_2048` exceed 100MB per objective file and must be regenerated locally (see `benchmarks/games/Guards/generator/README.md`). Their queries and reference Pareto fronts are included as normal.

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

This benchmark suite is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

**You are free to:**
- ✅ Use the benchmarks in your research
- ✅ Share and redistribute the benchmarks
- ✅ Use for commercial research
- ✅ Modify and build upon the benchmarks (e.g., new query sets, new objectives)

**Requirements:**
- 📝 **You MUST cite the paper** when using these benchmarks (see Citation section above)
- 📝 **You must indicate changes** if you modify and redistribute the benchmark files

See [LICENSE](LICENSE) for full terms.

---

## Sources & Licensing

- **DIMACS / DIMACS-Extended:** [9th DIMACS Implementation Challenge](http://www.dis.uniroma1.it/challenge9/)
- **GER10:** OpenStreetMap (ODbL) + SRTM elevation data (Funke et al. 2017)
- **Random-Cost Grid / NetMaker:** Synthetic (generated)
- **Guards:** GUARDS benchmark (Harabor et al. 2024)
- **Panda:** Generated RRG roadmaps

See individual benchmark READMEs for detailed attribution and licensing information.

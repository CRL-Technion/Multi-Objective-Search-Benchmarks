# NetMaker Benchmark Generator

Code to generate synthetic directed graphs using the NetMaker construction method.

## Setup

**Dependencies:**
- Python 3.7+ (standard library only)

No additional packages required.

## Generating the Benchmarks

The script `generate_netmaker.py` generates NetMaker graphs with default parameters.

**Basic usage:**
```bash
# Generate all benchmarks with default parameters
python generate_netmaker.py
```

This uses the default configuration:
- **Sizes:** 10, 20, 30 (= 10k, 20k, 30k nodes)
- **amin:** 1 (minimum out-degree)
- **amax:** 10 (maximum out-degree)
- **I_node:** [20, 50] (skip parameter for locality)
- **Graphs per set:** 2 (G01, G02)

**This generates 12 graph sets:**
```
netM-10_1amin_10amax_20i/  (G01, G02)
netM-10_1amin_10amax_50i/  (G01, G02)
netM-20_1amin_10amax_20i/  (G01, G02)
netM-20_1amin_10amax_50i/  (G01, G02)
netM-30_1amin_10amax_20i/  (G01, G02)
netM-30_1amin_10amax_50i/  (G01, G02)
```

Each graph set contains:
- `G01_cost1.gr`, `G01_cost2.gr`, `G01_cost3.gr` — 3 objectives for graph 1
- `G02_cost1.gr`, `G02_cost2.gr`, `G02_cost3.gr` — 3 objectives for graph 2
- `metadata.txt` — Graph statistics and parameters

## Advanced Usage

**Generate specific size:**
```bash
# Generate only 10k node graphs
python generate_netmaker.py --size 10
```

**Custom parameters:**
```bash
# Custom amin, amax, i_node values
python generate_netmaker.py --size 10 --amin 5 --amax 20 --i 50
```

**Multiple parameter sets:**
```bash
# Generate with multiple configurations
python generate_netmaker.py --amin 1 5 --amax 10 20 --i 20 50
```

## Output Structure

Graphs are saved in `graphs/` subdirectories:

```
generator/
└── graphs/
    ├── netM-10_1amin_10amax_20i/
    │   ├── G01_cost1.gr
    │   ├── G01_cost2.gr
    │   ├── G01_cost3.gr
    │   ├── G02_cost1.gr
    │   ├── G02_cost2.gr
    │   ├── G02_cost3.gr
    │   └── metadata.txt
    └── ...
```

After generation, move files to the benchmark maps directory:

```bash
# Move generated graphs to maps
mv graphs/* ../maps/
```

## Graph Construction

The generator creates directed graphs with:
- **Random permutation Hamiltonian cycle** — Connectivity backbone ensuring all queries have solutions
- **Additional locality arcs** — Bounded skip within window ±I_node/2
- **Out-degree range** — [amin+1, amax] per node (cycle gives +1 degree)
- **3 objectives** — Structured costs with negative correlation on cycle, random on additional arcs

**Parameters:**
- `amin` — Minimum additional out-degree (default: 1)
- `amax` — Maximum total out-degree (default: 10)
- `I_node` — Skip window half-width for locality arcs (default: 20 or 50)

**Cost Model (Two-Tier):**
- **Cycle edges:** Structured 3-interval assignment
  - Each arc gets one cost from each interval: [1,333], [334,666], [667,1000]
  - Interval-to-objective mapping randomly permuted per arc
  - Creates moderate negative correlation (ρ ≈ -0.44)
- **Additional edges:** 3 independent uniform random costs from [1, 99]
  - Near-zero correlation (ρ ≈ 0)

**Graph Properties:**
- Directed graph
- Strongly connected (Hamiltonian cycle guarantees connectivity)
- Integer costs, 1-indexed nodes (DIMACS format)
- Average out-degree: ~6.0

## References

Based on the NetMaker benchmark construction from:

> Raith, A. (2009). *Speed-up techniques for solving bi-objective shortest path problems*. University of Auckland, Department of Engineering Science, Technical Report 648.

> Maristany de las Casas, P., Borndörfer, R., Kruk, S., Sedeno-Noda, A. (2023). **Targeted Multiobjective Dijkstra Algorithm**. *Networks*, 82(4), 465–483. https://doi.org/10.1002/net.22174

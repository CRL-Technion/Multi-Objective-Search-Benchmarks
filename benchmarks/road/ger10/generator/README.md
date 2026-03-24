# GER10 Road Network Generator

Code to convert the German 10-objective road network to DIMACS format and extract connected subgraphs.

## Setup

**Dependencies:**
- Python 3.7+ (standard library only)

No additional packages required.

## Download Source Data

Download the ger10 dataset from:

**Original dataset:** https://www.dropbox.com/s/tclrjdkfhabu27h/ger10.zip

Extract the zip file. You should have:
- `ger.txt` — Node coordinates and edge connectivity
- `ger_metric10.txt` — Edge metrics (10 objectives per edge)

**Note:** These files are large (~2GB total).

## Step 1: Convert to DIMACS Format

The script `ger10_to_dimacs_gr.py` converts the downloaded ger10 files to DIMACS .gr format.

**Usage:**
```bash
python ger10_to_dimacs_gr.py <ger10_dir> [output_dir]
```

**Arguments:**
- `ger10_dir` — Directory containing `ger.txt` and `ger_metric10.txt`
- `output_dir` — Output directory (default: `dimacs_graphs`)

**Example:**
```bash
# If ger.txt and ger_metric10.txt are in current directory
python ger10_to_dimacs_gr.py . dimacs_graphs
```

**Note:** This processes 44+ million edges and may take several minutes.

**Outputs:**

This creates 10 files in `dimacs_graphs/`:
- `ger10_distance.gr` — Distance (meters)
- `ger10_travel_time.gr` — Travel time (seconds)
- `ger10_ascent.gr` — Positive height difference (0 for downhill)
- `ger10_large_roads.gr` — Distance on large roads (highways)
- `ger10_medium_roads.gr` — Distance on medium roads
- `ger10_small_roads.gr` — Distance on small village streets
- `ger10_gas_price.gr` — Fuel cost (0.1 cent precision)
- `ger10_energy.gr` — Electric vehicle energy consumption (Watts)
- `ger10_unit.gr` — Uniform 1 per edge (distinguishes curvy vs straight routes)
- `ger10_quietness.gr` — Penalty for large roads and city centers
- `ger10_metadata.txt` — Graph statistics

## Step 2: Extract Connected Subgraph (Optional)

The full ger10 graph is very large. For benchmarking, we extract a smaller connected subgraph.

The script `extract_connected_subgraph.py` performs BFS from a start node and extracts N connected nodes.

**Usage:**
```bash
python extract_connected_subgraph.py <start_node> <max_nodes> <objective>
```

**Arguments:**
- `start_node` — Node to start BFS from (e.g., 100000)
- `max_nodes` — Number of nodes to extract (e.g., 10000)
- `objective` — Process single objective or `all` for all 10 objectives

**Example:**
```bash
# Extract 10,000 connected nodes starting from node 100,000 for all objectives
python extract_connected_subgraph.py 100000 10000 all
```

**Outputs:**

This creates files in `dimacs_graphs/`:
- `ger10_distance_connected_10000.gr`
- `ger10_travel_time_connected_10000.gr`
- `ger10_ascent_connected_10000.gr`
- `ger10_large_roads_connected_10000.gr`
- `ger10_medium_roads_connected_10000.gr`
- `ger10_small_roads_connected_10000.gr`
- `ger10_gas_price_connected_10000.gr`
- `ger10_energy_connected_10000.gr`
- `ger10_unit_connected_10000.gr`
- `ger10_quietness_connected_10000.gr`

**Node ID remapping:** The extracted subgraph has node IDs remapped to contiguous 1-indexed range [1, 10000].

## Step 3: Move Files to Maps Directory

After generation, move the connected subgraph files to the benchmark maps directory:

```bash
mkdir -p ../maps/ger10_10000
mv dimacs_graphs/ger10_*_connected_10000.gr ../maps/ger10_10000/
```

## 10 Objectives Explained

1. **distance** — Euclidean distance (meters)
2. **travel_time** — Travel time (seconds)
3. **ascent** — Positive height difference (meters, 0 for downhill edges)
4. **large_roads** — Distance on large roads/highways (meters)
5. **medium_roads** — Distance on medium roads (meters)
6. **small_roads** — Distance on small village streets (meters)
7. **gas_price** — Fuel cost (0.1 cent precision)
8. **energy** — Electric vehicle energy consumption (Watts)
9. **unit** — Uniform cost per edge (1 per edge, for counting hops)
10. **quietness** — Penalty for large roads and dense urban areas

## Data Sources

- **Original dataset:** https://www.dropbox.com/s/tclrjdkfhabu27h/ger10.zip
- **Source paper:** Funke, S., Laue, S., Storandt, S. (2017). Personal Routes with High-Dimensional Costs and Dynamic Approximation Guarantees. SEA 2017.
- **Road network:** OpenStreetMap (© OpenStreetMap contributors, ODbL license)
- **Elevation data:** SRTM (Shuttle Radar Topography Mission)

## Graph Properties

**Full ger10 graph:**
- Nodes: ~4.8 million
- Arcs: ~44+ million

**Extracted subgraph (ger10_connected_10000):**
- Nodes: 10,000
- Arcs: ~19,164
- Connectivity: BFS subgraph from node 100,000
- Node IDs: Remapped to 1-indexed contiguous range

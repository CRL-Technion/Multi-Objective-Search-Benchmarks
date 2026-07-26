# DIMACS Extended Road Network Generator

Code to generate extended DIMACS road networks with additional objectives (elevation, avg degree, hop count).

## Setup

**Dependencies:**
- Python 3.7+
- Python package: `srtm.py` (for elevation data)

**Installation:**
```bash
pip install -r requirements.txt
```

## Download Required Files

Before running the generator, download the following files from the DIMACS website:

**Data source:** http://www.dis.uniroma1.it/challenge9/

### For New York (NY):

```bash
# Download distance graph
wget http://users.diag.uniroma1.it/challenge9/data/USA-road-d/USA-road-d.NY.gr.gz
gunzip USA-road-d.NY.gr.gz

# Download travel time graph
wget http://users.diag.uniroma1.it/challenge9/data/USA-road-t/USA-road-t.NY.gr.gz
gunzip USA-road-t.NY.gr.gz

# Download coordinate file
wget http://users.diag.uniroma1.it/challenge9/data/USA-road-d/USA-road-d.NY.co.gz
gunzip USA-road-d.NY.co.gz
```

### For Florida (FLA):

```bash
# Download distance graph
wget http://users.diag.uniroma1.it/challenge9/data/USA-road-d/USA-road-d.FLA.gr.gz
gunzip USA-road-d.FLA.gr.gz

# Download travel time graph
wget http://users.diag.uniroma1.it/challenge9/data/USA-road-t/USA-road-t.FLA.gr.gz
gunzip USA-road-t.FLA.gr.gz

# Download coordinate file
wget http://users.diag.uniroma1.it/challenge9/data/USA-road-d/USA-road-d.FLA.co.gz
gunzip USA-road-d.FLA.co.gz
```

**Place the downloaded files in the maps directories:**

For NY:
- `USA-road-d.NY.gr` → `../DIMACS/maps/NY/`
- `USA-road-t.NY.gr` → `../DIMACS/maps/NY/`
- `USA-road-d.NY.co` → place in generator directory or adjust path in script

For FLA:
- `USA-road-d.FLA.gr` → `../DIMACS/maps/FLA/`
- `USA-road-t.FLA.gr` → `../DIMACS/maps/FLA/`
- `USA-road-d.FLA.co` → place in generator directory or adjust path in script

**Note:** You may need to adjust the paths in the script (lines 22-23) to match your directory structure:
```python
DIMACS_DIR = SCRIPT_DIR.parent / "DIMACS" / "maps"  # adjust as needed
DIMACS_EXT_DIR = SCRIPT_DIR  # or your preferred location for .co files
```

## Generating the Benchmarks

The script `generate_objectives.py` creates 3, 4, or 5 objective variants of DIMACS road networks.

**Usage:**
```bash
python generate_objectives.py <map_name> <num_objectives>
```

**Arguments:**
- `map_name`: `NY` or `FLA`
- `num_objectives`: `3`, `4`, or `5`

**Examples:**

```bash
# Generate 3-objective NY graph
python generate_objectives.py NY 3

# Generate 4-objective NY graph
python generate_objectives.py NY 4

# Generate 5-objective NY graph
python generate_objectives.py NY 5

# Generate 5-objective FLA graph
python generate_objectives.py FLA 5
```

**Note:** First run will download SRTM elevation tiles (~90MB per tile). Elevations are cached to `elevation_cache_{MAP}.txt` for faster subsequent runs.

## Outputs

The script generates files in `graphs_{k}obj/` directory:

**Generated files (3 objectives):**
- `{MAP}_distance.gr` — Distance (copied from DIMACS)
- `{MAP}_travel_time.gr` — Travel time (copied from DIMACS)
- `{MAP}_elevation.gr` — **Newly computed** elevation difference (meters)

**Generated files (4 objectives - adds):**
- `{MAP}_avg_degree.gr` — **Newly computed** average node degree

**Generated files (5 objectives - adds):**
- `{MAP}_hop_count.gr` — **Newly computed** hop count (constant 1 per edge)

**Important:** The distance and travel time objectives are copied from the DIMACS source files (which you downloaded). Only the additional objectives (elevation, avg_degree, hop_count) are newly computed.

After generation, **move all generated files** to the benchmark maps directory:

```bash
# For NY 3-objective variant
mkdir -p ../maps/NY_3obj
mv graphs_3obj/NY_*.gr ../maps/NY_3obj/

# For NY 4-objective variant
mkdir -p ../maps/NY_4obj
mv graphs_4obj/NY_*.gr ../maps/NY_4obj/

# For NY 5-objective variant
mkdir -p ../maps/NY_5obj
mv graphs_5obj/NY_*.gr ../maps/NY_5obj/
```

This puts all objective files together in the maps directories where they belong.

## Objectives Explained

1. **Distance** — From DIMACS USA-road-d graphs (meters)
2. **Travel time** — From DIMACS USA-road-t graphs (seconds)
3. **Elevation difference** — `|elevation(dst) - elevation(src)|` computed from SRTM data (~90m resolution)
4. **Average endpoint outdegree** — `floor((outdegree(src) + outdegree(dst)) / 2)` — proxy for traffic density
5. **Hop count** — Constant 1 per edge (distinguishes curvy vs straight routes)

All objectives are non-negative with no negative cycles.

## Data Sources

- **Base graphs:** 9th DIMACS Implementation Challenge
- **Elevation data:** SRTM (Shuttle Radar Topography Mission) via `srtm.py` library
- **Outdegree and hop count:** Computed from graph topology

## Reference

> Demetrescu, C., Goldberg, A. V., & Johnson, D. S. (Eds.). *The Shortest Path Problem: Ninth DIMACS Implementation Challenge*. American Mathematical Society, 2009.

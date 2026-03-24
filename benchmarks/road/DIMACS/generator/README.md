# DIMACS Road Network Benchmark

Instructions for downloading the DIMACS road network graphs.

## ⚠️ Important Note

**The DIMACS graph files are NOT included in this repository.** They must be downloaded directly from the official DIMACS website. See instructions below.

## Download Instructions

The DIMACS graphs are provided in ready-to-use format by the 9th DIMACS Implementation Challenge. No processing is needed.

**Data source:** http://www.dis.uniroma1.it/challenge9/

### New York (NY)

Download the following files from http://users.diag.uniroma1.it/challenge9/download.shtml:

```bash
# Create NY directory
mkdir -p ../maps/NY

# Download distance objective (meters)
wget http://users.diag.uniroma1.it/challenge9/data/USA-road-d/USA-road-d.NY.gr.gz
gunzip USA-road-d.NY.gr.gz
mv USA-road-d.NY.gr ../maps/NY/

# Download travel time objective (seconds)
wget http://users.diag.uniroma1.it/challenge9/data/USA-road-t/USA-road-t.NY.gr.gz
gunzip USA-road-t.NY.gr.gz
mv USA-road-t.NY.gr ../maps/NY/
```

### Florida (FLA)

```bash
# Create FLA directory
mkdir -p ../maps/FLA

# Download distance objective (meters)
wget http://users.diag.uniroma1.it/challenge9/data/USA-road-d/USA-road-d.FLA.gr.gz
gunzip USA-road-d.FLA.gr.gz
mv USA-road-d.FLA.gr ../maps/FLA/

# Download travel time objective (seconds)
wget http://users.diag.uniroma1.it/challenge9/data/USA-road-t/USA-road-t.FLA.gr.gz
gunzip USA-road-t.FLA.gr.gz
mv USA-road-t.FLA.gr ../maps/FLA/
```

## File Structure

After downloading, you should have:

```
maps/
├── NY/
│   ├── USA-road-d.NY.gr    # Objective 1: Distance (meters)
│   └── USA-road-t.NY.gr    # Objective 2: Travel time (seconds)
└── FLA/
    ├── USA-road-d.FLA.gr   # Objective 1: Distance (meters)
    └── USA-road-t.FLA.gr   # Objective 2: Travel time (seconds)
```

## Graph Properties

**New York:**
- Nodes: 264,346
- Arcs: 733,846
- Format: DIMACS .gr format (1-indexed)

**Florida:**
- Nodes: 1,070,376
- Arcs: 2,712,798
- Format: DIMACS .gr format (1-indexed)

## Objectives

**Must be loaded in this order:**
1. Distance (USA-road-d.{MAP}.gr) — meters
2. Travel time (USA-road-t.{MAP}.gr) — seconds

## Reference

> Demetrescu, C., Goldberg, A. V., & Johnson, D. S. (Eds.). *The Shortest Path Problem: Ninth DIMACS Implementation Challenge*. American Mathematical Society, 2009.

#!/usr/bin/env python3
"""
DIMACS Multi-Objective Benchmark Generator

Generates 3, 4, or 5 objective variants of DIMACS road network graphs:
1. Distance (from DIMACS)
2. Travel time (from DIMACS)
3. Elevation difference (computed from SRTM elevation data)
4. Average node degree (computed from graph structure)
5. Hop count (constant 1 per edge)

All objectives are non-negative with no negative cycles.
"""

import sys
import os
from pathlib import Path
from collections import defaultdict


SCRIPT_DIR = Path(__file__).parent.absolute()
DIMACS_DIR = SCRIPT_DIR.parent / "DIMACS"
DIMACS_EXT_DIR = SCRIPT_DIR.parent / "DIMACS_EXT"


def parse_coordinates(co_file):
    """
    Parse DIMACS .co coordinate file.

    Format: v <node_id> <longitude_microdeg> <latitude_microdeg>
    Returns: dict mapping node_id -> (lat, lon) in degrees
    """
    coords = {}
    print(f"Parsing coordinates from {co_file}...")

    with open(co_file, 'r') as f:
        for line in f:
            if line.startswith('v'):
                parts = line.split()
                node_id = int(parts[1])
                lon_micro = int(parts[2])
                lat_micro = int(parts[3])
                # Convert microdegrees to degrees
                lat = lat_micro / 1_000_000.0
                lon = lon_micro / 1_000_000.0
                coords[node_id] = (lat, lon)

    print(f"  Loaded coordinates for {len(coords)} nodes")
    return coords


def get_elevation_srtm(lat, lon):
    """
    Get elevation at (lat, lon) using SRTM data.

    Requires: pip install srtm.py
    Downloads SRTM tiles automatically on first use.

    Returns: elevation in meters (or 0 if unavailable)
    """
    try:
        import srtm
        elevation_data = srtm.get_data()
        elev = elevation_data.get_elevation(lat, lon)
        return elev if elev is not None else 0
    except ImportError:
        print("ERROR: srtm.py not installed. Install with: pip install srtm.py")
        sys.exit(1)
    except Exception as e:
        print(f"Warning: Could not get elevation for ({lat}, {lon}): {e}")
        return 0


def compute_elevations(coords, cache_file=None):
    """
    Compute elevations for all nodes.

    Args:
        coords: dict mapping node_id -> (lat, lon)
        cache_file: optional file to cache elevations (speeds up re-runs)

    Returns: dict mapping node_id -> elevation (meters)
    """
    elevations = {}

    # Try to load from cache
    if cache_file and os.path.exists(cache_file):
        print(f"Loading elevations from cache: {cache_file}")
        with open(cache_file, 'r') as f:
            for line in f:
                if line.startswith('#'):
                    continue
                parts = line.strip().split()
                if len(parts) == 2:
                    node_id = int(parts[0])
                    elev = float(parts[1])
                    elevations[node_id] = elev
        print(f"  Loaded {len(elevations)} elevations from cache")
        return elevations

    # Compute elevations
    print(f"Computing elevations for {len(coords)} nodes...")
    print("  Note: First run will download SRTM tiles (~90MB per tile)")

    for i, (node_id, (lat, lon)) in enumerate(coords.items(), 1):
        if i % 10000 == 0:
            print(f"  Progress: {i}/{len(coords)} nodes...")

        elev = get_elevation_srtm(lat, lon)
        elevations[node_id] = elev

    # Save to cache
    if cache_file:
        print(f"Saving elevations to cache: {cache_file}")
        with open(cache_file, 'w') as f:
            f.write("# node_id elevation_meters\n")
            for node_id in sorted(elevations.keys()):
                f.write(f"{node_id} {elevations[node_id]}\n")

    print(f"  Computed elevations for {len(elevations)} nodes")
    return elevations


def parse_graph_structure(graph_file):
    """
    Parse graph structure to compute node degrees and edge list.

    Returns: (edges, node_degrees)
        edges: list of (src, dst, cost)
        node_degrees: dict mapping node_id -> degree
    """
    edges = []
    node_degrees = defaultdict(int)

    print(f"Parsing graph structure from {graph_file}...")

    with open(graph_file, 'r') as f:
        for line in f:
            if line.startswith('a'):
                parts = line.split()
                src = int(parts[1])
                dst = int(parts[2])
                cost = int(parts[3])
                edges.append((src, dst, cost))
                node_degrees[src] += 1
                node_degrees[dst] += 1  # Count in-degree too

    print(f"  Loaded {len(edges)} edges")
    print(f"  Computed degrees for {len(node_degrees)} nodes")

    return edges, node_degrees


def generate_multi_objective_graph(map_name, num_objectives):
    """
    Generate multi-objective graph with k=3,4,5 objectives.

    Objectives:
      1. Distance (from USA-road-d.*.gr)
      2. Travel time (from USA-road-t.*.gr)
      3. Elevation difference (computed from SRTM)
      4. Average node degree (computed from graph) [only if k >= 4]
      5. Hop count (constant 1) [only if k >= 5]
    """
    print("=" * 80)
    print(f"Generating {num_objectives}-objective graph for {map_name}")
    print("=" * 80)

    # Input files
    distance_file = DIMACS_DIR / f"USA-road-d.{map_name}.gr"
    travel_time_file = DIMACS_DIR / f"USA-road-t.{map_name}.gr"
    coord_file = DIMACS_EXT_DIR / f"USA-road-d.{map_name}.co"

    # Output files
    output_dir = SCRIPT_DIR / f"graphs_{num_objectives}obj"
    output_dir.mkdir(exist_ok=True)

    output_files = [
        output_dir / f"{map_name}_distance.gr",
        output_dir / f"{map_name}_travel_time.gr",
        output_dir / f"{map_name}_elevation.gr",
    ]
    if num_objectives >= 4:
        output_files.append(output_dir / f"{map_name}_avg_degree.gr")
    if num_objectives >= 5:
        output_files.append(output_dir / f"{map_name}_hop_count.gr")

    # Check input files exist
    for f in [distance_file, travel_time_file, coord_file]:
        if not f.exists():
            print(f"ERROR: Required file not found: {f}")
            sys.exit(1)

    # Step 1: Parse coordinates
    coords = parse_coordinates(coord_file)

    # Step 2: Compute elevations (with caching)
    cache_file = SCRIPT_DIR / f"elevation_cache_{map_name}.txt"
    elevations = compute_elevations(coords, cache_file=cache_file)

    # Step 3: Parse graph structure (use distance graph as base)
    edges_distance, node_degrees = parse_graph_structure(distance_file)

    # Step 4: Parse travel time graph
    print(f"Parsing travel times from {travel_time_file}...")
    edges_travel = {}
    with open(travel_time_file, 'r') as f:
        for line in f:
            if line.startswith('a'):
                parts = line.split()
                src = int(parts[1])
                dst = int(parts[2])
                cost = int(parts[3])
                edges_travel[(src, dst)] = cost
    print(f"  Loaded {len(edges_travel)} travel time edges")

    # Step 5: Generate objective files
    print(f"\nGenerating {num_objectives} objective files...")

    num_nodes = len(coords)
    num_edges = len(edges_distance)

    # Objective 1: Distance
    print(f"  Writing objective 1: distance")
    with open(output_files[0], 'w') as f:
        f.write("c DIMACS Multi-Objective Benchmark - Objective 1: Distance\n")
        f.write(f"c Map: {map_name}\n")
        f.write(f"c Source: 9th DIMACS Challenge\n")
        f.write(f"p sp {num_nodes} {num_edges}\n")
        for src, dst, cost in edges_distance:
            f.write(f"a {src} {dst} {cost}\n")

    # Objective 2: Travel time
    print(f"  Writing objective 2: travel_time")
    with open(output_files[1], 'w') as f:
        f.write("c DIMACS Multi-Objective Benchmark - Objective 2: Travel Time\n")
        f.write(f"c Map: {map_name}\n")
        f.write(f"c Source: 9th DIMACS Challenge\n")
        f.write(f"p sp {num_nodes} {num_edges}\n")
        for src, dst, _ in edges_distance:
            cost = edges_travel.get((src, dst), 0)
            f.write(f"a {src} {dst} {cost}\n")

    # Objective 3: Elevation difference
    print(f"  Writing objective 3: elevation")
    with open(output_files[2], 'w') as f:
        f.write("c DIMACS Multi-Objective Benchmark - Objective 3: Elevation Difference\n")
        f.write(f"c Map: {map_name}\n")
        f.write(f"c Source: Computed from SRTM elevation data\n")
        f.write(f"c Cost: |elevation(dst) - elevation(src)| in meters\n")
        f.write(f"p sp {num_nodes} {num_edges}\n")
        for src, dst, _ in edges_distance:
            elev_src = elevations.get(src, 0)
            elev_dst = elevations.get(dst, 0)
            cost = abs(elev_dst - elev_src)
            f.write(f"a {src} {dst} {int(cost)}\n")

    # Objective 4: Average node degree (if k >= 4)
    if num_objectives >= 4:
        print(f"  Writing objective 4: avg_degree")
        with open(output_files[3], 'w') as f:
            f.write("c DIMACS Multi-Objective Benchmark - Objective 4: Average Node Degree\n")
            f.write(f"c Map: {map_name}\n")
            f.write(f"c Source: Computed from graph structure\n")
            f.write(f"c Cost: floor((degree(src) + degree(dst)) / 2)\n")
            f.write(f"p sp {num_nodes} {num_edges}\n")
            for src, dst, _ in edges_distance:
                deg_src = node_degrees[src]
                deg_dst = node_degrees[dst]
                cost = (deg_src + deg_dst) // 2
                f.write(f"a {src} {dst} {cost}\n")

    # Objective 5: Hop count (if k >= 5)
    if num_objectives >= 5:
        print(f"  Writing objective 5: hop_count")
        with open(output_files[4], 'w') as f:
            f.write("c DIMACS Multi-Objective Benchmark - Objective 5: Hop Count\n")
            f.write(f"c Map: {map_name}\n")
            f.write(f"c Source: Constant cost per edge\n")
            f.write(f"c Cost: 1 (uniform per edge)\n")
            f.write(f"p sp {num_nodes} {num_edges}\n")
            for src, dst, _ in edges_distance:
                f.write(f"a {src} {dst} 1\n")

    print(f"\n✓ Generated {num_objectives} objective files in {output_dir}/")
    print("=" * 80)


def main():
    if len(sys.argv) < 3:
        print("Usage: python generate_objectives.py <map_name> <num_objectives>")
        print("")
        print("Arguments:")
        print("  map_name        : NY or FLA")
        print("  num_objectives  : 3, 4, or 5")
        print("")
        print("Example:")
        print("  python generate_objectives.py NY 3")
        print("  python generate_objectives.py NY 4")
        print("  python generate_objectives.py NY 5")
        print("  python generate_objectives.py FLA 5")
        sys.exit(1)

    map_name = sys.argv[1]
    num_objectives = int(sys.argv[2])

    if map_name not in ['NY', 'FLA']:
        print("ERROR: map_name must be 'NY' or 'FLA'")
        sys.exit(1)

    if num_objectives not in [3, 4, 5]:
        print("ERROR: num_objectives must be 3, 4, or 5")
        sys.exit(1)

    generate_multi_objective_graph(map_name, num_objectives)

    print("\nNext steps:")
    print(f"  1. Verify the generated files in graphs_{num_objectives}obj/")
    print(f"  2. Run experiments: ./run_experiments_{num_objectives}obj_{map_name}.py")


if __name__ == "__main__":
    main()

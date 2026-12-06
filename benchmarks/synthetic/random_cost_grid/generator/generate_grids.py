#!/usr/bin/env python3
"""
Grid Random Benchmark Generator

Generates 2D grid graphs with random arc costs for multi-objective shortest path benchmarks.
Based on the grid instances from [Sedeño-Noda & Raith 2015].

Grid Structure:
- Rectangular grid of width x height
- Source node 's' connected to all nodes in leftmost column
- All nodes in rightmost column connected to target node 't'
- Each grid node has arcs only to its right and down neighbors (directed, acyclic)
- Arc costs selected randomly from [1, 10] for each objective

Grid Sizes:
- Width x and Height y: multiples of 50 between 300 and 600
- 49 grids total: G1-G49
"""

import random
import os
from pathlib import Path


# Configuration
WIDTHS = list(range(300, 650, 50))   # [300, 350, 400, 450, 500, 550, 600]
HEIGHTS = list(range(300, 650, 50))  # [300, 350, 400, 450, 500, 550, 600]
RANDOM_SEED = 42
MIN_COST = 1
MAX_COST = 10

SCRIPT_DIR = Path(__file__).parent.absolute()
GRAPHS_DIR = SCRIPT_DIR / "graphs"


def node_id(x, y, width, height):
    """Convert grid coordinates (x, y) to node ID."""
    return y * width + x + 1


def generate_grid_graph(width, height, num_objectives, output_files):
    """
    Generate a single grid graph with multiple objectives.

    Args:
        width: Grid width
        height: Grid height
        num_objectives: Number of objectives (2, 3, or 4)
        output_files: List of output file paths (one per objective)

    Returns:
        Dictionary with graph statistics
    """
    # Calculate nodes and arcs
    grid_nodes = width * height
    source_id = 0  # Special source node 's'
    target_id = grid_nodes + 1  # Special target node 't'
    total_nodes = grid_nodes + 2  # grid nodes + source + target

    # Count arcs:
    # - Source to leftmost column: height arcs
    # - Rightmost column to target: height arcs
    # - Internal grid connections: (width-1)*height + width*(height-1)
    internal_arcs = (width - 1) * height + width * (height - 1)
    total_arcs = height + height + internal_arcs

    # Generate random costs for all arcs
    arc_list = []

    # 1. Source node to leftmost column (x=0, all y)
    for y in range(height):
        target_node = node_id(0, y, width, height)
        costs = [random.randint(MIN_COST, MAX_COST) for _ in range(num_objectives)]
        arc_list.append((source_id, target_node, costs))

    # 2. Grid internal connections (right and down arcs only)
    for y in range(height):
        for x in range(width):
            current = node_id(x, y, width, height)

            # Right neighbor
            if x < width - 1:
                neighbor = node_id(x + 1, y, width, height)
                costs = [random.randint(MIN_COST, MAX_COST) for _ in range(num_objectives)]
                arc_list.append((current, neighbor, costs))

            # Down neighbor
            if y < height - 1:
                neighbor = node_id(x, y + 1, width, height)
                costs = [random.randint(MIN_COST, MAX_COST) for _ in range(num_objectives)]
                arc_list.append((current, neighbor, costs))

    # 3. Rightmost column to target node (x=width-1, all y)
    for y in range(height):
        source_node = node_id(width - 1, y, width, height)
        costs = [random.randint(MIN_COST, MAX_COST) for _ in range(num_objectives)]
        arc_list.append((source_node, target_id, costs))

    # Write to separate files for each objective
    for obj_idx in range(num_objectives):
        with open(output_files[obj_idx], 'w') as f:
            # Header comments
            f.write(f"c Grid Random Benchmark - Objective {obj_idx + 1}\n")
            f.write(f"c Grid dimensions: {width} x {height}\n")
            f.write(f"c Source node: 0 (connected to leftmost column)\n")
            f.write(f"c Target node: {target_id} (connected from rightmost column)\n")
            f.write(f"c Arc costs: random integers in [{MIN_COST}, {MAX_COST}]\n")
            f.write(f"c Random seed: {RANDOM_SEED}\n")
            f.write(f"c\n")
            f.write(f"p sp {total_nodes} {total_arcs}\n")

            # Write arcs
            for src, dst, costs in arc_list:
                f.write(f"a {src} {dst} {costs[obj_idx]}\n")

    return {
        'width': width,
        'height': height,
        'nodes': total_nodes,
        'arcs': total_arcs,
        'source': source_id,
        'target': target_id
    }


def generate_all_grids(num_objectives):
    """Generate all 49 grid instances for a given number of objectives."""

    obj_dir = GRAPHS_DIR / f"{num_objectives}obj"
    obj_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n{'='*80}")
    print(f"Generating Grid Random Benchmark - {num_objectives} Objectives")
    print(f"{'='*80}")
    print(f"Output directory: {obj_dir}/")
    print(f"Random seed: {RANDOM_SEED}")
    print(f"Arc costs: random integers in [{MIN_COST}, {MAX_COST}]")
    print(f"\nGenerating {len(HEIGHTS)} x {len(WIDTHS)} = {len(HEIGHTS) * len(WIDTHS)} grids...")
    print(f"{'-'*80}")

    grid_num = 1
    all_stats = []

    for height in HEIGHTS:
        for width in WIDTHS:
            grid_name = f"G{grid_num:02d}"

            # Output files for each objective
            output_files = [
                obj_dir / f"{grid_name}_cost{i+1}.gr"
                for i in range(num_objectives)
            ]

            # Generate grid
            stats = generate_grid_graph(width, height, num_objectives, output_files)
            stats['name'] = grid_name
            all_stats.append(stats)

            print(f"[{grid_num:2d}/49] {grid_name}: {width}x{height} "
                  f"({stats['nodes']:,} nodes, {stats['arcs']:,} arcs)")

            grid_num += 1

    print(f"{'-'*80}")
    print(f"✓ Generated {len(all_stats)} grids in {obj_dir}/")

    # Save metadata
    metadata_file = obj_dir / "metadata.txt"
    with open(metadata_file, 'w') as f:
        f.write(f"Grid Random Benchmark - {num_objectives} Objectives\n")
        f.write(f"{'='*60}\n\n")
        f.write(f"Random seed: {RANDOM_SEED}\n")
        f.write(f"Arc costs: random integers in [{MIN_COST}, {MAX_COST}]\n")
        f.write(f"Number of grids: {len(all_stats)}\n\n")
        f.write(f"Grid Statistics:\n")
        f.write(f"{'-'*60}\n")
        f.write(f"{'Name':<8} {'Width':<8} {'Height':<8} {'Nodes':<12} {'Arcs':<12}\n")
        f.write(f"{'-'*60}\n")

        for stats in all_stats:
            f.write(f"{stats['name']:<8} {stats['width']:<8} {stats['height']:<8} "
                   f"{stats['nodes']:<12} {stats['arcs']:<12}\n")

    print(f"✓ Saved metadata to {metadata_file}")
    print(f"{'='*80}\n")

    return all_stats


def main():
    import sys

    print("Grid Random Benchmark Generator")
    print("Generates 2D grid graphs with random arc costs")
    print()

    if len(sys.argv) > 1:
        # Generate specific number of objectives
        num_obj = int(sys.argv[1])
        if num_obj not in [2, 3, 4]:
            print("ERROR: Number of objectives must be 2, 3, or 4")
            sys.exit(1)

        random.seed(RANDOM_SEED)
        generate_all_grids(num_obj)
    else:
        # Generate all variants
        print("Generating all variants (2, 3, and 4 objectives)...")
        print()

        for num_obj in [2, 3, 4]:
            random.seed(RANDOM_SEED)  # Reset seed for each variant
            generate_all_grids(num_obj)


if __name__ == "__main__":
    main()

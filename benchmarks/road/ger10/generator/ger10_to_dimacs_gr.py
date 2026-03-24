#!/usr/bin/env python3
"""
Convert ger10 (German road network) to DIMACS .gr format with 10 objectives.
Objectives: distance, travel_time, ascent, large_roads, medium_roads, small_roads,
            gas_price, energy, unit, quietness
"""

import os
import sys


def parse_ger10(ger_file, metric_file, output_dir):
    """
    Parse ger10 files and convert to DIMACS .gr format.

    ger_file format:
    - Line 1: number of nodes
    - Line 2: number of edges
    - Lines 3 to (2 + num_nodes): latitude longitude (one per node, 1-indexed)
    - Lines (3 + num_nodes) onwards: source target distance (edge connectivity)

    metric_file format (one line per edge):
    - 10 values per edge representing the 10 objectives
    - Values: distance, time, ascent, large_roads, medium_roads, small_roads,
              gas_price, energy, unit, quietness
    """

    print("Reading ger10 header...")
    with open(ger_file, 'r') as f:
        num_nodes = int(f.readline().strip())
        num_edges = int(f.readline().strip())

    print(f"Number of nodes: {num_nodes:,}")
    print(f"Number of edges: {num_edges:,}")

    # Define the 10 objectives
    objectives = [
        ('distance', 0, 'Euclidean distance (meters)'),
        ('travel_time', 1, 'Travel time (seconds)'),
        ('ascent', 2, 'Positive height difference (meters)'),
        ('large_roads', 3, 'Distance on large roads (meters)'),
        ('medium_roads', 4, 'Distance on medium roads (meters)'),
        ('small_roads', 5, 'Distance on small roads (meters)'),
        ('gas_price', 6, 'Gas price (0.1 cent units)'),
        ('energy', 7, 'Energy consumption for EVs (Watt)'),
        ('unit', 8, 'Unit cost (1 per edge)'),
        ('quietness', 9, 'Quietness penalty')
    ]

    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    instance_name = "ger10"

    # Open all objective files for writing
    print("\nCreating DIMACS .gr files for each objective...")
    obj_files = {}
    for obj_name, obj_idx, obj_description in objectives:
        filepath = os.path.join(output_dir, f"{instance_name}_{obj_name}.gr")
        f = open(filepath, 'w')
        f.write(f"c German road network (ger10) - {obj_description}\n")
        f.write(f"c Source: OpenStreetMap (OSM)\n")
        f.write(f"c Elevation data: SRTM\n")
        f.write(f"c Total objectives: 10\n")
        f.write(f"p sp {num_nodes} {num_edges}\n")
        obj_files[obj_idx] = f
        print(f"  Created: {filepath}")

    # Process edges
    print("\nProcessing edges...")
    print("This will take some time for 44M+ edges...")

    edge_count = 0
    report_interval = 5000000  # Report every 5M edges

    with open(ger_file, 'r') as gf, open(metric_file, 'r') as mf:
        # Skip header and node coordinates in ger.txt
        gf.readline()  # num_nodes
        gf.readline()  # num_edges

        for _ in range(num_nodes):
            gf.readline()  # Skip coordinates

        # Now read edges from both files simultaneously
        for edge_line in gf:
            # Read edge connectivity from ger.txt
            parts = edge_line.strip().split()
            if len(parts) < 3:
                continue

            source = parts[0]
            target = parts[1]
            # parts[2] is distance, which is also in metric file

            # Read corresponding metrics from ger_metric10.txt
            metric_line = mf.readline().strip()
            if not metric_line:
                print(f"Warning: Metric file ended early at edge {edge_count}")
                break

            metrics = metric_line.split()
            if len(metrics) < 10:
                print(f"Warning: Edge {edge_count} has fewer than 10 metrics")
                continue

            # Write arc to each objective file
            for obj_name, obj_idx, _ in objectives:
                cost = metrics[obj_idx]
                obj_files[obj_idx].write(f"a {source} {target} {cost}\n")

            edge_count += 1

            if edge_count % report_interval == 0:
                print(f"  Processed {edge_count:,} / {num_edges:,} edges ({100*edge_count/num_edges:.1f}%)")

    print(f"\nTotal edges processed: {edge_count:,}")

    # Close all files
    for f in obj_files.values():
        f.close()

    # Calculate graph statistics
    print("\nCalculating graph statistics...")
    out_degree = {}

    # Re-read edges to calculate statistics (can't keep all in memory)
    with open(ger_file, 'r') as gf:
        gf.readline()  # Skip num_nodes
        gf.readline()  # Skip num_edges
        for _ in range(num_nodes):
            gf.readline()  # Skip coordinates

        for edge_line in gf:
            parts = edge_line.strip().split()
            if len(parts) >= 2:
                source = int(parts[0])
                out_degree[source] = out_degree.get(source, 0) + 1

    nodes_with_outgoing = len(out_degree)
    avg_out_degree_nonzero = sum(out_degree.values()) / nodes_with_outgoing if nodes_with_outgoing else 0
    avg_out_degree_all = edge_count / num_nodes if num_nodes > 0 else 0
    max_out_degree = max(out_degree.values()) if out_degree else 0
    min_out_degree = min(out_degree.values()) if out_degree else 0

    # Create metadata
    create_metadata(output_dir, num_nodes, edge_count, nodes_with_outgoing,
                   avg_out_degree_nonzero, avg_out_degree_all, min_out_degree, max_out_degree)

    print("\nConversion complete!")
    return True


def create_metadata(output_dir, num_nodes, num_edges, nodes_with_outgoing,
                   avg_out_degree_nonzero, avg_out_degree_all, min_out_degree, max_out_degree):
    """Create metadata file with graph statistics."""
    instance_name = "ger10"
    metadata_file = os.path.join(output_dir, f"{instance_name}_metadata.txt")

    with open(metadata_file, 'w') as f:
        f.write(f"Instance: {instance_name}\n")
        f.write(f"Graph: German road network from OpenStreetMap\n")
        f.write(f"Elevation data: SRTM\n")
        f.write(f"Number of nodes: {num_nodes}\n")
        f.write(f"Number of arcs: {num_edges}\n")
        f.write(f"Nodes with outgoing edges: {nodes_with_outgoing}\n")
        f.write(f"Avg out-degree (non-zero nodes): {avg_out_degree_nonzero:.2f}\n")
        f.write(f"Avg out-degree (all nodes): {avg_out_degree_all:.2f}\n")
        f.write(f"Min out-degree: {min_out_degree}\n")
        f.write(f"Max out-degree: {max_out_degree}\n")
        f.write(f"Number of objectives: 10\n")
        f.write(f"Objectives: distance, travel_time, ascent, large_roads, medium_roads, small_roads, gas_price, energy, unit, quietness\n")
        f.write(f"\nObjective descriptions:\n")
        f.write(f"  - distance: Euclidean distance (meters)\n")
        f.write(f"  - travel_time: Travel time (seconds)\n")
        f.write(f"  - ascent: Positive height difference (meters, 0 for downhill)\n")
        f.write(f"  - large_roads: Distance on large roads (meters)\n")
        f.write(f"  - medium_roads: Distance on medium roads (meters)\n")
        f.write(f"  - small_roads: Distance on small village streets (meters)\n")
        f.write(f"  - gas_price: Gas price (0.1 cent units)\n")
        f.write(f"  - energy: Electric vehicle energy consumption (Watt)\n")
        f.write(f"  - unit: Uniform cost per edge (1 per edge, for counting hops)\n")
        f.write(f"  - quietness: Penalty for large roads and dense areas\n")

    print(f"Created metadata: {metadata_file}")


def main():
    if len(sys.argv) < 2:
        print("Usage: python ger10_to_dimacs_gr.py <ger10_dir> [output_dir]")
        print("\nExpected files in ger10_dir:")
        print("  - ger.txt: node coordinates and edge connectivity")
        print("  - ger_metric10.txt: edge metrics (10 objectives)")
        sys.exit(1)

    ger10_dir = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else "dimacs_graphs"

    ger_file = os.path.join(ger10_dir, 'ger.txt')
    metric_file = os.path.join(ger10_dir, 'ger_metric10.txt')

    if not os.path.exists(ger_file):
        print(f"Error: {ger_file} not found")
        sys.exit(1)

    if not os.path.exists(metric_file):
        print(f"Error: {metric_file} not found")
        sys.exit(1)

    success = parse_ger10(ger_file, metric_file, output_dir)

    if success:
        print("\n" + "="*80)
        print("SUCCESS: ger10 converted to DIMACS .gr format")
        print("="*80)
        print(f"\nOutput directory: {output_dir}")
        print("\n10 objective files created:")
        objectives = ['distance', 'travel_time', 'ascent', 'large_roads', 'medium_roads',
                     'small_roads', 'gas_price', 'energy', 'unit', 'quietness']
        for obj in objectives:
            print(f"  - ger10_{obj}.gr")
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()

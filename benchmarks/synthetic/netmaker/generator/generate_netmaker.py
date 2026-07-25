#!/usr/bin/env python3
"""
NetMaker Benchmark Generator

Generates Modern Deterministic NetMaker (netM-n, d=3) instances for
multi-objective shortest path benchmarks.

Graph Structure:
- N = n * 1000 nodes (n ∈ {5,10,15,20,25,30})
- Random Hamiltonian cycle for connectivity
- Additional arcs with bounded skip (out-degree ∈ [out_min, out_max])
- 3 objectives with costs in [1, 1000]
- 20 random (s,t) query pairs per graph

Key Parameters:
- out_min, out_max: Out-degree bounds (default: 6, 12)
- I_node: Node-interval skip bound (default: N/10)
- G: Number of graphs per size group (default: 10)
- Q: Number of queries per graph (default: 20)
"""

import random
import os
from pathlib import Path


# Configuration
SIZE_GROUPS = [10, 20, 30]  # n values (N = n * 1000)
GRAPHS_PER_GROUP = 2  # G (per density regime)
QUERIES_PER_GRAPH = 50  # Q
NUM_OBJECTIVES = 3
GLOBAL_SEED = 66

# Default parameters (Maristany's standard configuration)
DEFAULT_AMIN = 1
DEFAULT_AMAX = 10
DEFAULT_I = 20  # I_node value directly, not percentage

MIN_COST = 1
MAX_COST = 1000

# Cost ranges for structured correlation (scorr)
COST_LOW = (1, 333)
COST_MID = (334, 666)
COST_HIGH = (667, 1000)

SCRIPT_DIR = Path(__file__).parent.absolute()
GRAPHS_DIR = SCRIPT_DIR / "graphs"
QUERIES_DIR = SCRIPT_DIR / "query_data"


def generate_hamiltonian_cycle(N, rng):
    """
    Generate a random permutation Hamiltonian cycle.

    Creates cycle following a random permutation of nodes. This creates diverse
    base graph structure and prevents predictable routing patterns, resulting in
    larger Pareto fronts. Matches the original NetMaker paper implementation.

    Args:
        N: Number of nodes
        rng: Random number generator

    Returns:
        List of N directed edges forming a random permutation cycle
    """
    # Random permutation of nodes [1..N]
    permutation = list(range(1, N + 1))
    rng.shuffle(permutation)

    # Create cycle: π[0] → π[1] → π[2] → ... → π[N-1] → π[0]
    edges = []
    for i in range(N - 1):
        edges.append((permutation[i], permutation[i + 1]))

    # Close the cycle
    edges.append((permutation[N - 1], permutation[0]))

    return edges


def add_additional_arcs(N, cycle_edges, out_min, out_max, I_node, rng):
    """
    Add additional arcs with bounded skip to achieve target out-degree.

    Args:
        N: Number of nodes
        cycle_edges: List of cycle edges
        out_min: Minimum out-degree
        out_max: Maximum out-degree
        I_node: Node-interval skip bound
        rng: Random number generator

    Returns:
        List of all edges (cycle + additional)
    """
    # Track current out-degree and neighbors for each node
    out_degree = {u: 0 for u in range(1, N + 1)}
    out_neighbors = {u: set() for u in range(1, N + 1)}

    # Add cycle edges to tracking
    all_edges = cycle_edges.copy()
    for u, v in cycle_edges:
        out_degree[u] += 1
        out_neighbors[u].add(v)

    # Add additional arcs for each node
    half = I_node // 2

    for u in range(1, N + 1):
        # Decide target total out-degree for this node
        # amin, amax define the range of FINAL total out-degree
        # But since cycle already gives degree 1, actual range is [amin+1, amax]
        target_out = rng.randint(out_min + 1, out_max)
        need = target_out - out_degree[u]

        if need <= 0:
            continue

        # Define allowed target window [L, R]
        L = max(1, u - half)
        R = min(N, u + half)

        # Sample targets
        attempts = 0
        max_attempts = need * 10  # Avoid infinite loops

        while need > 0 and attempts < max_attempts:
            v = rng.randint(L, R)

            # Check constraints
            if v != u and v not in out_neighbors[u]:
                all_edges.append((u, v))
                out_neighbors[u].add(v)
                out_degree[u] += 1
                need -= 1

            attempts += 1

        # If attempts exhausted, use fallback strategy
        if need > 0:
            # Build candidate list
            candidates = [v for v in range(L, R + 1)
                         if v != u and v not in out_neighbors[u]]
            rng.shuffle(candidates)

            # Take what we need
            for v in candidates[:need]:
                all_edges.append((u, v))
                out_neighbors[u].add(v)
                out_degree[u] += 1

    return all_edges


def assign_costs_scorr(edges, rng, is_cycle_edge, low=COST_LOW, mid=COST_MID, high=COST_HIGH):
    """
    Structured cost assignment for NetMaker (scorr model).

    Cycle edges — 3-interval structured model:
      Each arc gets exactly one cost component from each of the three intervals:
        Low:  [1,   333]
        Mid:  [334, 666]
        High: [667, 1000]
      Which objective (0, 1, 2) receives which interval is randomly permuted
      per arc. The actual value within the chosen interval is also random.
      This ensures every arc spans the full cost range across objectives,
      creating rich Pareto trade-offs while keeping costs between 1 and 1000.

    Additional edges — cheap shortcuts:
      Each objective gets an independent uniform random cost in [1, 99].

    Args:
        edges: List of (u, v) edges
        rng: Random number generator
        is_cycle_edge: List of booleans indicating if edge is part of cycle
        low: Low interval (default COST_LOW = (1, 333))
        mid: Mid interval (default COST_MID = (334, 666))
        high: High interval (default COST_HIGH = (667, 1000))

    Returns:
        List of (u, v, costs) where costs is a list of 3 objective values
    """
    intervals = [low, mid, high]
    edges_with_costs = []

    for i, (u, v) in enumerate(edges):
        if is_cycle_edge[i]:
            # Randomly assign each interval to a different objective
            assignment = [0, 1, 2]
            rng.shuffle(assignment)
            costs = [0, 0, 0]
            for obj_idx, interval_idx in enumerate(assignment):
                lo, hi = intervals[interval_idx]
                costs[obj_idx] = rng.randint(lo, hi)
        else:
            # Additional edges: cheap shortcuts [1, 99]
            costs = [rng.randint(1, 99) for _ in range(3)]

        edges_with_costs.append((u, v, costs))

    return edges_with_costs


def generate_queries(N, num_queries, rng):
    """
    Generate random (s, t) query pairs with maximum separation.

    Forces s from first 10% of nodes, t from last 10% of nodes.
    This ensures hard queries with large Pareto fronts.

    Args:
        N: Number of nodes
        num_queries: Number of queries to generate
        rng: Random number generator

    Returns:
        List of (s, t) pairs
    """
    queries = []

    # Source nodes from first 10%
    s_min = 1
    s_max = max(2, N // 10)

    # Target nodes from last 10%
    t_min = max(s_max + 1, (9 * N) // 10)
    t_max = N

    attempts = 0
    max_attempts = num_queries * 100

    while len(queries) < num_queries and attempts < max_attempts:
        s = rng.randint(s_min, s_max)
        t = rng.randint(t_min, t_max)

        # Check constraints
        if s != t and (s, t) not in queries:
            queries.append((s, t))

        attempts += 1

    # Fallback if we couldn't get enough queries
    while len(queries) < num_queries:
        s = rng.randint(1, N)
        t = rng.randint(1, N)

        if s != t and (s, t) not in queries:
            queries.append((s, t))

    return queries


def generate_graph(N, graph_id, seed, out_min, out_max, i_node):
    """
    Generate a single NetMaker graph instance.

    Args:
        N: Number of nodes
        graph_id: Graph identifier
        seed: Random seed for this graph
        out_min: Minimum out-degree (amin)
        out_max: Maximum out-degree (amax)
        i_node: Skip/interval parameter (I_node value directly)

    Returns:
        Tuple of (edges_with_costs, stats)
    """
    rng = random.Random(seed)
    I_node = i_node  # Use directly, not as percentage

    # Step 1-2: Generate Hamiltonian cycle
    cycle_edges = generate_hamiltonian_cycle(N, rng)

    # Step 3: Add additional arcs with bounded skip
    all_edges = add_additional_arcs(N, cycle_edges, out_min, out_max, I_node, rng)

    # Step 4: Mark which edges are from the cycle
    num_cycle_edges = len(cycle_edges)
    is_cycle_edge = [i < num_cycle_edges for i in range(len(all_edges))]

    # Step 5: Assign costs (cycle edges expensive, additional edges cheap)
    edges_with_costs = assign_costs_scorr(all_edges, rng, is_cycle_edge)

    # Step 5: Generate queries (DISABLED - queries are pre-defined in benchmark)
    # queries = generate_queries(N, QUERIES_PER_GRAPH, rng)

    stats = {
        'nodes': N,
        'edges': len(edges_with_costs),
        'cycle_edges': len(cycle_edges),
        'avg_out_degree': len(edges_with_costs) / N,
        'i_node': I_node
    }

    return edges_with_costs, stats


def save_graph(edges_with_costs, output_files, N, out_min, out_max, i_node, seed):
    """
    Save graph in DIMACS format with separate files per objective.

    Format (DIMACS shortest path):
        p sp N M
        a u v cost

    Args:
        edges_with_costs: List of (u, v, costs) tuples
        output_files: List of output file paths (one per objective)
        N: Number of nodes
        out_min: Minimum out-degree
        out_max: Maximum out-degree
        i_node: Skip/interval parameter (I_node value)
        seed: Random seed used
    """
    if not edges_with_costs:
        return

    M = len(edges_with_costs)
    I_node = i_node

    # Write separate file for each objective
    for obj_idx, output_file in enumerate(output_files):
        with open(output_file, 'w') as f:
            # Header comments
            f.write(f"c NetMaker Benchmark - Structured 3-Interval Cost Model\n")
            f.write(f"c Objective {obj_idx + 1} of {NUM_OBJECTIVES}\n")
            f.write(f"c Nodes: {N}\n")
            f.write(f"c Edges: {M}\n")
            f.write(f"c Out-degree range: [{out_min}, {out_max}] (amin, amax)\n")
            f.write(f"c Skip parameter: I_node = {I_node}\n")
            f.write(f"c Cost model: Structured intervals (cycle) / cheap shortcuts (additional)\n")
            f.write(f"c   Cycle edges: each arc has one cost per interval [1,333], [334,666], [667,1000]\n")
            f.write(f"c                interval-to-objective assignment randomly permuted per arc\n")
            f.write(f"c   Additional edges: uniform random in [1, 99] per objective\n")
            f.write(f"c Random seed: {seed}\n")
            f.write(f"c\n")
            f.write(f"p sp {N} {M}\n")

            # Arcs (DIMACS format: a u v cost)
            for u, v, costs in edges_with_costs:
                f.write(f"a {u} {v} {costs[obj_idx]}\n")


def save_queries(queries, output_file):
    """
    Save queries in simple format.

    Format:
        s t
    """
    with open(output_file, 'w') as f:
        f.write(f"c NetMaker Queries\n")
        f.write(f"c Format: s t\n")
        f.write(f"c\n")
        for s, t in queries:
            f.write(f"{s} {t}\n")


def generate_size_group(n, graphs_per_group, density_regime):
    """
    Generate all graphs for a size group netM-n with specific density regime.

    Args:
        n: Size multiplier (N = n * 1000)
        graphs_per_group: Number of graphs to generate
        density_regime: Dict with amin, amax, i_node
    """
    N = n * 1000
    amin = density_regime['amin']
    amax = density_regime['amax']
    i_node = density_regime['i_node']
    density_name = density_regime['name']

    # Naming: always include parameters in name
    group_name = f"netM-{n}_{density_name}"

    # Create subdirectory for this size group + density
    group_graphs_dir = GRAPHS_DIR / group_name
    group_graphs_dir.mkdir(parents=True, exist_ok=True)

    I_node = i_node

    print(f"\n{'='*80}")
    print(f"Generating {group_name} (N={N:,} nodes)")
    print(f"{'='*80}")
    print(f"Output directory: {group_graphs_dir}/")
    print(f"Graphs per group: {graphs_per_group}")
    print(f"Out-degree range: [{amin}, {amax}] (amin, amax)")
    print(f"Skip parameter: I_node = {I_node}")
    print(f"Cost model: Structured intervals (cycle [1,333]/[334,666]/[667,1000], additional [1,99])")
    print(f"{'-'*80}")

    all_stats = []

    for graph_id in range(1, graphs_per_group + 1):
        graph_name = f"G{graph_id:02d}"
        seed = GLOBAL_SEED + (n * 1000) + (hash(density_name) % 1000) + graph_id

        # Generate graph
        edges_with_costs, stats = generate_graph(
            N, graph_id, seed, amin, amax, i_node
        )

        # Save graph (separate file per objective)
        output_files = [
            group_graphs_dir / f"{graph_name}_cost{obj_idx + 1}.gr"
            for obj_idx in range(NUM_OBJECTIVES)
        ]
        save_graph(edges_with_costs, output_files, N, amin, amax, i_node, seed)

        # Save queries (DISABLED - queries are pre-defined in benchmark)
        # query_file = QUERIES_DIR / f"{group_name}_{graph_name}_queries.txt"
        # save_queries(queries, query_file)

        stats['name'] = f"{group_name}_{graph_name}"
        # stats['queries'] = len(queries)
        stats['density_regime'] = density_name
        all_stats.append(stats)

        print(f"[{graph_id:2d}/{graphs_per_group}] {graph_name}: "
              f"{stats['nodes']:,} nodes, {stats['edges']:,} edges "
              f"(avg out-degree: {stats['avg_out_degree']:.2f})")

    print(f"{'-'*80}")
    print(f"✓ Generated {len(all_stats)} graphs for {group_name}")

    # Save metadata
    metadata_file = group_graphs_dir / "metadata.txt"
    with open(metadata_file, 'w') as f:
        f.write(f"NetMaker Benchmark - {group_name}\n")
        f.write(f"{'='*60}\n\n")
        f.write(f"Size: N = {N:,} nodes\n")
        f.write(f"Density regime: {density_name}\n")
        f.write(f"Out-degree range: [{amin}, {amax}] (avg ~{(amin+amax)/2:.1f})\n")
        f.write(f"Skip parameter: I_node = {I_node}\n")
        f.write(f"Graphs: {len(all_stats)}\n")
        f.write(f"Cost range: [{MIN_COST}, {MAX_COST}] per objective\n")
        f.write(f"Objectives: {NUM_OBJECTIVES}\n\n")
        f.write(f"Graph Statistics:\n")
        f.write(f"{'-'*60}\n")
        f.write(f"{'Name':<25} {'Nodes':<10} {'Edges':<10} {'Avg Out-Deg':<12}\n")
        f.write(f"{'-'*60}\n")

        for stats in all_stats:
            f.write(f"{stats['name']:<25} {stats['nodes']:<10} {stats['edges']:<10} "
                   f"{stats['avg_out_degree']:<12.2f}\n")

    print(f"✓ Saved metadata to {metadata_file}")
    print(f"{'='*80}\n")

    return all_stats


def main():
    import sys
    import argparse

    parser = argparse.ArgumentParser(
        description="NetMaker Benchmark Generator - Modern Deterministic (d=3)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate all size groups with default parameters (amin=2, amax=10, i=20)
  python3 generate_netmaker.py

  # Generate specific size group with default parameters
  python3 generate_netmaker.py --size 10

  # Generate with custom parameters
  python3 generate_netmaker.py --size 10 --amin 5 --amax 20 --i 50

  # Generate Martins' full parameter grid (72 sets: 6 sizes × 12 param combos)
  python3 generate_netmaker.py --martins

  # Generate Martins' grid for specific size only
  python3 generate_netmaker.py --martins --size 10
        """
    )

    parser.add_argument('--size', '-n', type=int, nargs='+',
                        help=f'Size group(s) to generate. Options: {SIZE_GROUPS}. Default: all')
    parser.add_argument('--amin', type=int, nargs='+', default=[DEFAULT_AMIN],
                        help=f'Minimum out-degree(s). Default: {DEFAULT_AMIN}')
    parser.add_argument('--amax', type=int, nargs='+', default=[DEFAULT_AMAX],
                        help=f'Maximum out-degree(s). Default: {DEFAULT_AMAX}')
    parser.add_argument('--i', type=int, nargs='+', dest='i_node', default=[20, 50],
                        help=f'Skip parameter(s) I_node. Default: [20, 50]')
    parser.add_argument('--graphs', '-g', type=int, default=GRAPHS_PER_GROUP,
                        help=f'Graphs per parameter set. Default: {GRAPHS_PER_GROUP}')
    parser.add_argument('--martins', action='store_true',
                        help='Use Martins parameter grid (amin=[1,5], amax=[10,20,40], i_node=[20,50])')

    args = parser.parse_args()

    # Apply Martins preset if requested
    if args.martins:
        args.amin = [1, 5]
        args.amax = [10, 20, 40]
        args.i_node = [20, 50]
        if args.graphs == GRAPHS_PER_GROUP:  # Only override if user didn't specify
            args.graphs = 1

    print("NetMaker Benchmark Generator")
    print("Modern Deterministic NetMaker (d=3)")
    print()

    # Create output directories
    GRAPHS_DIR.mkdir(parents=True, exist_ok=True)
    # QUERIES_DIR.mkdir(parents=True, exist_ok=True)  # Disabled - queries are pre-defined

    # Determine size groups
    size_groups = args.size if args.size else SIZE_GROUPS

    # Validate size groups
    for n in size_groups:
        if n not in SIZE_GROUPS:
            print(f"ERROR: Size group {n} not in {SIZE_GROUPS}")
            sys.exit(1)

    # Create parameter grid
    param_grid = []
    for amin in args.amin:
        for amax in args.amax:
            for i_val in args.i_node:
                # Validate parameters
                if amin >= amax:
                    print(f"ERROR: amin ({amin}) must be < amax ({amax})")
                    sys.exit(1)
                if i_val <= 0:
                    print(f"ERROR: i_node ({i_val}) must be > 0")
                    sys.exit(1)

                # Create regime name based on parameters
                name = f"{amin}amin_{amax}amax_{i_val}i"

                param_grid.append({
                    'name': name,
                    'amin': amin,
                    'amax': amax,
                    'i_node': i_val
                })

    # Print configuration
    print(f"Size groups: {size_groups}")
    print(f"Parameter sets: {len(param_grid)}")
    for regime in param_grid:
        print(f"  - {regime['name']}: amin={regime['amin']}, amax={regime['amax']}, i_node={regime['i_node']}")
    print(f"Graphs per parameter set: {args.graphs}")
    print(f"Total graphs to generate: {len(size_groups) * len(param_grid) * args.graphs}")
    print()

    total_graphs = 0
    total_instances = 0

    for n in size_groups:
        for regime in param_grid:
            stats = generate_size_group(n, args.graphs, regime)
            total_graphs += len(stats)
            total_instances += len(stats) * QUERIES_PER_GRAPH

        print(f"\n{'='*80}")
        print(f"SUMMARY")
        print(f"{'='*80}")
        print(f"Size groups: {len(SIZE_GROUPS)}")
        print(f"Total graphs: {total_graphs}")
        print(f"Total instances: {total_instances}")
        print(f"{'='*80}\n")


if __name__ == "__main__":
    main()

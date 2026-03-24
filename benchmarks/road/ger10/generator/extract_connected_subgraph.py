#!/usr/bin/env python3
import sys
from collections import deque
import os

start_node = int(sys.argv[1]) if len(sys.argv) > 1 else 1
max_nodes = int(sys.argv[2]) if len(sys.argv) > 2 else 100000
base_objective = sys.argv[3] if len(sys.argv) > 3 else 'travel_time'

# All 10 objectives
all_objectives = [
    'distance', 'travel_time', 'ascent', 'large_roads', 'medium_roads',
    'small_roads', 'gas_price', 'energy', 'unit', 'quietness'
]

# Determine if we should process all objectives or just one
process_all = (base_objective == 'all')
objectives_to_process = all_objectives if process_all else [base_objective]

# Pass 1: Build adjacency list using the base objective file
base_file = f'dimacs_graphs/ger10_{objectives_to_process[0]}.gr'

adj = {}
comments = []

print(f"Pass 1: Building adjacency list from {base_file}...", file=sys.stderr)
with open(base_file, 'r') as f:
    for i, line in enumerate(f):
        if i % 5000000 == 0 and i > 0:
            print(f"  Processed {i} lines...", file=sys.stderr)
        if line.startswith('c'):
            comments.append(line.rstrip())
        elif line.startswith('a'):
            parts = line.split()
            src, dst = int(parts[1]), int(parts[2])
            if src not in adj:
                adj[src] = []
            adj[src].append(dst)

# Pass 2: BFS to find connected component
print(f"Pass 2: BFS from node {start_node} to get {max_nodes} connected nodes...", file=sys.stderr)
visited = set()
queue = deque([start_node])
visited.add(start_node)
nodes_in_order = [start_node]

while queue and len(visited) < max_nodes:
    node = queue.popleft()
    if node in adj:
        for neighbor in adj[node]:
            if neighbor not in visited and len(visited) < max_nodes:
                visited.add(neighbor)
                queue.append(neighbor)
                nodes_in_order.append(neighbor)

print(f"Extracted {len(visited)} connected nodes", file=sys.stderr)

# Create mapping from old IDs to new contiguous IDs
node_mapping = {old_id: new_id for new_id, old_id in enumerate(nodes_in_order, start=1)}
del adj  # Free memory

# Pass 3: Extract edges for each objective
for obj_idx, objective in enumerate(objectives_to_process):
    input_file = f'dimacs_graphs/ger10_{objective}.gr'
    output_file = f'dimacs_graphs/ger10_{objective}_connected_{len(visited)}.gr'

    if not os.path.exists(input_file):
        print(f"Pass 3 ({obj_idx+1}/{len(objectives_to_process)}): Skipping {objective} (file not found)", file=sys.stderr)
        continue

    print(f"Pass 3 ({obj_idx+1}/{len(objectives_to_process)}): Extracting edges for {objective}...", file=sys.stderr)

    edges = []
    comments_obj = []

    with open(input_file, 'r') as f:
        for i, line in enumerate(f):
            if i % 5000000 == 0 and i > 0:
                print(f"  Processed {i} lines...", file=sys.stderr)
            if line.startswith('c'):
                comments_obj.append(line.rstrip())
            elif line.startswith('a'):
                parts = line.split()
                src, dst = int(parts[1]), int(parts[2])
                if src in visited and dst in visited:
                    new_src = node_mapping[src]
                    new_dst = node_mapping[dst]
                    weights = ' '.join(parts[3:])
                    edges.append(f"a {new_src} {new_dst} {weights}")

    # Write to output file
    with open(output_file, 'w') as f:
        for c in comments_obj:
            print(c, file=f)
        print(f"c Extracted connected component from node {start_node}", file=f)
        print(f"c Contains {len(visited)} nodes", file=f)
        print(f"c Node IDs remapped to 1..{len(visited)}", file=f)

        print(f"p sp {len(visited)} {len(edges)}", file=f)
        for edge in edges:
            print(edge, file=f)

    print(f"  ✓ Created {output_file} with {len(edges)} edges", file=sys.stderr)

print(f"\nDone! Processed {len(objectives_to_process)} objective(s)", file=sys.stderr)

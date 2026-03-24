# File Format Reference

This document describes all file formats used in the benchmark suite.

---

## Graph Files (.gr)

All graph instances use the **DIMACS graph format** for shortest-path problems.

### Format Specification

```
c <comment line>
c <comment line>
...
p sp <num_nodes> <num_arcs>
a <src> <dst> <cost>
a <src> <dst> <cost>
...
```

### Fields

- `c` — Comment line (optional, ignored by parsers)
- `p sp N M` — Problem line declaring N nodes and M arcs
- `a u v w` — Arc from node u to node v with cost w

### Properties

- **Node indexing:** 1-indexed (nodes numbered 1 to N)
- **Costs:** Non-negative integers
- **Multi-objective instances:** Each objective stored in a separate `.gr` file
- **Directed graphs:** All benchmarks use directed edges (undirected graphs represented as bidirectional edge pairs)

### Example

```
c Example 2-objective graph with 4 nodes, 6 arcs
c Objective 1: Distance
p sp 4 6
a 1 2 100
a 2 1 100
a 2 3 150
a 3 2 150
a 3 4 200
a 4 3 200
```

For a 2-objective instance, you would have two files:
- `graph_c1.gr` (objective 1: distance)
- `graph_c2.gr` (objective 2: travel time)

Both files have the same graph structure (same nodes and arcs), but different cost values.

---

## Query Files (.csv)

Query sets define the start-goal pairs and epsilon values for evaluation.

### Format Specification

```
query_id,source,target,eps
0001,123,456,0.00
0002,123,456,0.01
...
```

### Fields

- `query_id` — Unique identifier for the query (format: 0001, 0002, ...)
- `source` — Source node ID (1-indexed, matching .gr files)
- `target` — Target node ID (1-indexed, matching .gr files)
- `eps` — Epsilon value for ε-approximate solutions

### Epsilon Values

All benchmarks use the same four epsilon values:
- `0.00` — Exact Pareto-optimal solutions
- `0.01` — 1% approximation
- `0.05` — 5% approximation
- `0.10` — 10% approximation

**Note:** Each unique start-goal pair appears 4 times (once per epsilon value).

### Special Fields

Some benchmarks include additional fields:

#### Grid benchmarks:
```
query_id,grid,source,target,eps
0001,G01,0,90001,0.00
```
- `grid` — Grid instance identifier (e.g., G01, G02)

#### NetMaker benchmarks:
```
query_id,graph,source,target,eps
0001,netM-10_1amin_10amax_20i_G01,142,9876,0.00
```
- `graph` — Full graph identifier with parameters

---

## Pareto Front Files

Reference Pareto-optimal solution sets for each query.

### Format Specification

Space-separated objective values, one solution per line:

```
cost1 cost2 cost3 ...
cost1 cost2 cost3 ...
```

### Properties

- **One file per query:** Named by query_id (e.g., `0001.txt`, `0002.txt`)
- **One solution per line:** Each line represents one Pareto-optimal path
- **Objective ordering:** Costs appear in the same order as objective files (c1, c2, c3, ...)
- **Empty files:** If no path exists between source and target, the file is empty

### Examples

#### 2-objective Pareto front:
```
1240 18
1260 15
1300 12
```
This represents 3 Pareto-optimal paths with costs (1240, 18), (1260, 15), and (1300, 12).

#### 3-objective Pareto front:
```
347 891 521
423 567 612
501 488 703
```

#### Empty solution (disconnected query):
```
(empty file)
```

---

## Algorithm

All reference Pareto front files were computed using **NAMOA*dr** from the [A*pex codebase](https://github.com/HanZhang39/A-pex).

NAMOA*dr is a multi-objective search algorithm capable of computing both exact Pareto-optimal solution sets (ε = 0) and ε-approximate solution sets using ε-dominance.

---

## Loading Data: Quick Start

### Python Example

```python
# Load graph for objective 1
nodes, edges = {}, []
with open('graph_c1.gr') as f:
    for line in f:
        if line.startswith('p sp'):
            num_nodes, num_arcs = map(int, line.split()[2:])
        elif line.startswith('a'):
            _, u, v, cost = line.split()
            edges.append((int(u), int(v), int(cost)))

# Load queries
import csv
queries = []
with open('queries.csv') as f:
    reader = csv.DictReader(f)
    for row in reader:
        queries.append({
            'source': int(row['source']),
            'target': int(row['target']),
            'eps': float(row['eps'])
        })

# Load Pareto front for query 0001
pareto_front = []
with open('pareto_fronts/0001.txt') as f:
    for line in f:
        costs = list(map(int, line.split()))
        pareto_front.append(costs)
```

---

## Additional Resources

- **DIMACS Challenge:** http://www.dis.uniroma1.it/challenge9/
- **Graph formats:** See individual benchmark READMEs for objective-specific details
- **Repository:** See main README.md for benchmark descriptions and citations

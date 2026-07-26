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

Query sets define the fixed start-goal pairs for each benchmark instance. All queries are evaluated at ε = 0 (exact); this suite does not publish ε-approximate solution sets (see [Algorithm](#algorithm) below).

### Format Specification

```
query_id,source,target
0001,123,456
0002,789,321
...
```

### Fields

- `query_id` — Unique identifier for the query (format: 0001, 0002, ...)
- `source` — Source node ID (1-indexed, matching .gr files)
- `target` — Target node ID (1-indexed, matching .gr files)

### Special Fields

Some benchmarks include an additional identifying column:

#### Grid benchmarks:
```
query_id,grid,source,target
0001,G01,0,90001
```
- `grid` — Grid instance identifier (e.g., G01, G02)

#### NetMaker benchmarks:
```
query_id,graph,source,target
0001,netM-10_1amin_10amax_20i_G01,142,9876
```
- `graph` — Full graph identifier with parameters

---

## Solver Stats Files (`*_solver_stats.csv`)

Alongside each queries CSV, a matching stats file reports the reference solver's outcome for every query in that instance (same `query_id`s, one row each).

### Format Specification

```
query_id,status,runtime_sec,expanded_nodes,generated_nodes,pareto_size,peak_memory_mib
0001,ok,0.968427,4208342,4808049,776,537.238
0002,timeout,timeout,,,,
```

### Fields

- `query_id` — Matches the corresponding row in the queries CSV
- `status` — `ok` (solved within the timeout) or `timeout` (see [Algorithm](#algorithm))
- `runtime_sec` — Wall-clock solver runtime in seconds; the literal string `timeout` for timed-out queries
- `expanded_nodes` — Number of search nodes expanded
- `generated_nodes` — Number of search nodes generated
- `pareto_size` — Cardinality of the returned Pareto-optimal solution set
- `peak_memory_mib` — Peak resident memory in MiB

For `status=timeout` rows, `expanded_nodes`, `generated_nodes`, `pareto_size`, and `peak_memory_mib` are left blank: the search was interrupted before completion, so any partial front or counters are not a verified, Pareto-optimal result and are not published (see [Pareto Front Files](#pareto-front-files) below).

---

## Pareto Front Files

Reference exact ($\varepsilon=0$) Pareto-optimal solution sets, one file per successfully solved query.

### Format Specification

Space-separated objective values, one solution per line:

```
cost1 cost2 cost3 ...
cost1 cost2 cost3 ...
```

### Properties

- **One file per solved query:** Named by query_id (e.g., `query_0001.txt`, `query_0002.txt`)
- **One solution per line:** Each line represents one Pareto-optimal path
- **Objective ordering:** Costs appear in the same order as objective files (c1, c2, c3, ...)
- **Empty files:** If no path exists between source and target, the file is empty (a valid Pareto front of size 0)
- **No file for timed-out queries:** If the corresponding `solver_stats.csv` row has `status=timeout`, no pareto-front file exists for that query_id. Query pairs that time out are not silently dropped from the benchmark: they remain listed in the queries CSV so the full standardized query set stays intact, and the timeout is recorded explicitly in the stats file, but no unverified partial front is published.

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

All reference Pareto front files were computed using **NWMOA\*** ([bitbucket.org/s-ahmadi/multiobj](https://bitbucket.org/s-ahmadi/multiobj)). **LTMOA\*** ([github.com/HanZhang39/MultiObjectiveSearch](https://github.com/HanZhang39/MultiObjectiveSearch)), an independent implementation, cross-validates NWMOA*'s output on the queries both algorithms solve. The published Pareto front files are NWMOA*'s own solution sets; LTMOA* may time out or exhaust memory on a query where NWMOA* succeeds (or vice versa), so not every published front has a matching LTMOA* result, but every query where both succeeded was confirmed to agree.

Each query was run with a **24-hour timeout**. Queries that did not complete within this window are recorded with `status=timeout` in the solver-stats CSV and have no published Pareto front (see above), rather than an unverified, possibly-suboptimal partial result.

Approximate ($\varepsilon > 0$) solution sets are not published in this repository: they are not unique benchmark artifacts, since they depend on the approximation algorithm's own design choices (e.g., merge strategies) in addition to the chosen $\varepsilon$. They can be reproduced using **A\*pex** ([github.com/HanZhang39/A-pex](https://github.com/HanZhang39/A-pex)) against the fixed queries and graphs published here.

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
            'query_id': row['query_id'],
            'source': int(row['source']),
            'target': int(row['target']),
        })

# Load solver stats (status, runtime, node counts, pareto size)
stats = {}
with open('queries_solver_stats.csv') as f:
    for row in csv.DictReader(f):
        stats[row['query_id']] = row

# Load Pareto front for query 0001 (only exists if stats['0001']['status'] == 'ok')
pareto_front = []
with open('pareto_fronts/query_0001.txt') as f:
    for line in f:
        costs = list(map(int, line.split()))
        pareto_front.append(costs)
```

---

## Additional Resources

- **DIMACS Challenge:** http://www.dis.uniroma1.it/challenge9/
- **Graph formats:** See individual benchmark READMEs for objective-specific details
- **Repository:** See main README.md for benchmark descriptions and citations

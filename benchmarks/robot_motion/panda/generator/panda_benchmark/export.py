"""
export.py — Export PRM graph to disk and build a NetworkX graph.

Outputs
-------
<output_dir>/
    nodes.txt          — one config per line, space-separated floats
    edges.txt          — tab-separated: i  j  c1  c2
    meta.json          — benchmark metadata
    query_data/
        queries.txt    — tab-separated: source_id  target_id
    pareto_fronts/
        README.txt     — placeholder explaining how to generate Pareto fronts
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import networkx as nx
import numpy as np


# ---------------------------------------------------------------------------
# File export
# ---------------------------------------------------------------------------

def export_graph(
    nodes: np.ndarray,
    edges: List[Tuple[int, int, float, float]],
    meta: Dict[str, Any],
    output_dir: str,
) -> Path:
    """
    Write nodes, edges, and metadata to *output_dir*.

    Parameters
    ----------
    nodes : np.ndarray, shape (N, nq)
        Valid joint configurations.
    edges : list of (i, j, c1, c2)
        Undirected edges with bi-objective costs.
    meta : dict
        Benchmark metadata to serialise as meta.json.
        Should include keys: robot, algo, scene, N, r (or k), seed, dq_step,
        epsilon, delta_s_mode, n_queries, objectives, optimization,
        pareto_fronts.
    output_dir : str or Path
        Directory to write into (created if it does not exist).

    Returns
    -------
    out_path : Path
        Resolved output directory path.
    """
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    # --- nodes.txt ---
    nodes_file = out_path / "nodes.txt"
    with open(nodes_file, "w") as f:
        f.write("# node_id  " + "  ".join(f"q{i}" for i in range(nodes.shape[1])) + "\n")
        for idx, q in enumerate(nodes):
            coords = "  ".join(f"{v:.10f}" for v in q)
            f.write(f"{idx}  {coords}\n")

    # --- edges.txt ---
    # Determine number of objectives from first edge
    if edges:
        n_costs = len(edges[0]) - 2  # Subtract i, j to get number of cost values
    else:
        n_costs = 2  # Default to 2 objectives if no edges

    edges_file = out_path / "edges.txt"
    with open(edges_file, "w") as f:
        header = "# u\tv\t" + "\t".join(f"c{k+1}" for k in range(n_costs)) + "\n"
        f.write(header)
        for edge in edges:
            i, j = int(edge[0]), int(edge[1])
            costs = edge[2:]
            cost_str = "\t".join(f"{c:.10f}" for c in costs)
            f.write(f"{i}\t{j}\t{cost_str}\n")

    # --- meta.json ---
    meta_file = out_path / "meta.json"
    # Augment with actual graph statistics
    meta_out = dict(meta)
    meta_out["n_nodes"] = int(len(nodes))
    meta_out["n_edges"] = int(len(edges))
    with open(meta_file, "w") as f:
        json.dump(meta_out, f, indent=2)

    # --- pareto_fronts placeholder ---
    pf_dir = out_path / "pareto_fronts"
    pf_dir.mkdir(exist_ok=True)
    readme = pf_dir / "README.txt"
    if not readme.exists():
        readme.write_text(
            "Pareto fronts are not included in the benchmark artifact.\n"
            "Run a MOS solver (e.g. BOA*, NAMOA*) on the queries in\n"
            "../query_data/queries.txt using the graph in ../edges.txt\n"
            "to generate them.\n"
        )

    # --- DIMACS .gr files (one per objective) ---
    export_dimacs(edges, len(nodes), out_path)

    print(f"[export] Written to {out_path}")
    print(f"         {len(nodes)} nodes  |  {len(edges)} edges")
    return out_path


# ---------------------------------------------------------------------------
# DIMACS .gr export
# ---------------------------------------------------------------------------

def export_dimacs(
    edges: List[Tuple[int, int, float, ...]],
    n_nodes: int,
    out_path: Path,
    scale: int = 1_000_000,
) -> None:
    """
    Write one DIMACS Challenge 9 (.gr) file per objective.

    Format
    ------
    c  <comment>
    p sp <n_nodes> <n_arcs>
    a  <u>  <v>  <weight>
    ...

    Conventions
    -----------
    - Nodes are 1-indexed (DIMACS standard).
    - Edges are written in **both** directions (undirected graph).
    - Float costs are scaled to integers: weight = round(|cost| * scale).
    - c1 → graph_c1.gr  (joint-space path length)
    - c2...cn → graph_c2.gr, ... (clearance objectives)

    Parameters
    ----------
    edges : list of (i, j, c1, c2, ...)   — 0-indexed node IDs, variable cost count
    n_nodes : int
    out_path : Path                       — output directory (already created)
    scale : int
        Multiplier to convert float costs to integer arc weights.
        Default 1 000 000 gives 6 decimal digits of precision.
    """
    if not edges:
        print(f"[export] No edges to export")
        return

    n_arcs = len(edges) * 2  # both directions for undirected graph
    n_objectives = len(edges[0]) - 2  # Subtract i, j

    # Objective descriptions
    obj_descriptions = ["path_length"] + [f"link_{k}_clearance" for k in range(1, n_objectives)]

    for obj_idx in range(n_objectives):
        obj_name = f"c{obj_idx + 1}"
        gr_path = out_path / f"graph_{obj_name}.gr"

        with open(gr_path, "w") as f:
            f.write(f"c DIMACS SP graph — Panda Multi-Objective Benchmark\n")
            f.write(f"c Objective {obj_idx + 1}: {obj_descriptions[obj_idx]}\n")
            f.write(f"c Nodes are 1-indexed. Arc weights = round(|cost| * {scale}).\n")
            f.write(f"p sp {n_nodes} {n_arcs}\n")

            for edge in edges:
                i, j = int(edge[0]), int(edge[1])
                cost = edge[2 + obj_idx]
                w = round(abs(cost) * scale)   # Scale to integer (0 is allowed in DIMACS)
                u, v = i + 1, j + 1  # 0-indexed → 1-indexed
                f.write(f"a {u} {v} {w}\n")
                f.write(f"a {v} {u} {w}\n")

    obj_files = ", ".join(f"graph_c{i+1}.gr" for i in range(n_objectives))
    print(f"[export] DIMACS files: {obj_files}  (scale={scale})")


# ---------------------------------------------------------------------------
# NetworkX graph
# ---------------------------------------------------------------------------

def build_graph(
    nodes: np.ndarray,
    edges: List[Tuple[int, int, float, ...]],
) -> nx.Graph:
    """
    Build an undirected NetworkX graph with cost edge attributes.

    Parameters
    ----------
    nodes : np.ndarray, shape (N, nq)
    edges : list of (i, j, c1, c2, ...) — variable number of costs

    Returns
    -------
    G : nx.Graph
        Nodes are integer IDs 0..N-1.
        Each edge has attributes 'c1', 'c2', ... (as many as provided).
    """
    G = nx.Graph()
    G.add_nodes_from(range(len(nodes)))

    for edge in edges:
        i, j = int(edge[0]), int(edge[1])
        costs = edge[2:]
        # Create edge attributes dict: {c1: ..., c2: ..., ...}
        edge_attrs = {f"c{k+1}": float(costs[k]) for k in range(len(costs))}
        G.add_edge(i, j, **edge_attrs)

    return G


# ---------------------------------------------------------------------------
# Query generation
# ---------------------------------------------------------------------------

def generate_queries(
    G: nx.Graph,
    output_dir: str,
    n_queries: int = 50,
    seed: Optional[int] = None,
) -> List[Tuple[int, int]]:
    """
    Sample n_queries random (source, target) pairs from the largest
    connected component of G and write them to
    <output_dir>/query_data/queries.txt.

    Parameters
    ----------
    G : nx.Graph
        The roadmap graph (output of build_graph).
    output_dir : str or Path
        Root output directory (same as passed to export_graph).
    n_queries : int
        Number of (s, t) pairs to generate.
    seed : int or None
        RNG seed for reproducibility.

    Returns
    -------
    queries : list of (source_id, target_id)
    """
    rng = np.random.default_rng(seed)

    # Identify the largest connected component
    components = sorted(nx.connected_components(G), key=len, reverse=True)
    lcc = list(components[0])

    if len(lcc) < 2:
        raise RuntimeError(
            f"Largest connected component has only {len(lcc)} node(s) — "
            "cannot generate queries. Increase N or r/k."
        )

    lcc_arr = np.array(lcc)
    queries: List[Tuple[int, int]] = []
    attempts = 0
    max_attempts = n_queries * 100

    while len(queries) < n_queries and attempts < max_attempts:
        attempts += 1
        s, t = rng.choice(lcc_arr, size=2, replace=False)
        if s != t:
            queries.append((int(s), int(t)))

    if len(queries) < n_queries:
        raise RuntimeError(
            f"Could only generate {len(queries)} unique queries after "
            f"{max_attempts} attempts (requested {n_queries})."
        )

    # Write query_data/queries.csv
    EPS_VALUES = [0.00, 0.01, 0.05, 0.10]

    out_path = Path(output_dir)
    queries_dir = out_path / "query_data"
    queries_dir.mkdir(exist_ok=True)
    queries_file = queries_dir / "queries.csv"
    with open(queries_file, "w") as f:
        f.write("query_id,source,target,eps\n")
        row_id = 1
        for s, t in queries:
            for eps in EPS_VALUES:
                f.write(f"{row_id:04d},{s},{t},{eps:.2f}\n")
                row_id += 1

    lcc_frac = len(lcc) / G.number_of_nodes()
    print(
        f"[export] Generated {len(queries)} queries × {len(EPS_VALUES)} eps values "
        f"= {len(queries) * len(EPS_VALUES)} rows in queries.csv "
        f"(LCC covers {lcc_frac:.1%} of {G.number_of_nodes()} nodes)"
    )
    return queries


# ---------------------------------------------------------------------------
# Helper: auto-derive output directory from run parameters
# ---------------------------------------------------------------------------

def make_output_dir(
    algo: str,
    scene: str,
    N: int,
    mode: Optional[str] = None,
    r: Optional[float] = None,
    k: Optional[int] = None,
    seed: int = 42,
    base: str = "benchmarks",
    multi_objective: bool = False,
) -> str:
    """
    Auto-derive a canonical output directory path from run parameters.

    Examples
    --------
    >>> make_output_dir("prm", "tabletop", 2000, mode="radius", r=1.0, seed=42)
    'benchmarks/panda_prm/tabletop/N2000_r1.0_seed42'

    >>> make_output_dir("prm", "tabletop", 2000, mode="knn", k=10, seed=42)
    'benchmarks/panda_prm/tabletop/N2000_k10_seed42'

    >>> make_output_dir("prm", "tabletop", 2000, mode="knn", k=10, seed=42, multi_objective=True)
    'benchmarks/panda_prm/tabletop/N2000_k10_seed42_multi_clearance'

    >>> make_output_dir("rrg", "tabletop", 2000, r=1.0, seed=42)
    'benchmarks/panda_rrg/tabletop/N2000_r1.0_seed42'
    """
    # RRG uses radius-based connection (no mode parameter)
    if algo == "rrg":
        if r is None:
            raise ValueError("r must be provided for RRG")
        run_tag = f"N{N}_r{r}_seed{seed}"
    # PRM can use radius or knn mode
    elif algo == "prm":
        if mode is None:
            raise ValueError("mode must be provided for PRM")
        if mode == "radius":
            if r is None:
                raise ValueError("r must be provided when mode='radius'")
            run_tag = f"N{N}_r{r}_seed{seed}"
        elif mode == "knn":
            if k is None:
                raise ValueError("k must be provided when mode='knn'")
            run_tag = f"N{N}_k{k}_seed{seed}"
        else:
            raise ValueError(f"Unknown mode '{mode}'. Choose 'radius' or 'knn'.")
    else:
        raise ValueError(f"Unknown algo '{algo}'")

    # Add multi-objective suffix
    if multi_objective:
        run_tag += "_multi_clearance"

    return os.path.join(base, f"panda_{algo}", scene, run_tag)

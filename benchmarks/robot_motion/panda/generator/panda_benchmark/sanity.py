"""
sanity.py — Sanity checks and validation for a built PRM benchmark.

Functions
---------
check_connectivity(G)
    Report connected-component statistics; warn if LCC < 80% of nodes.

print_statistics(G, edges)
    Print degree histogram summary and c1/c2 distribution stats.

validate_queries(G, queries)
    Confirm every (s, t) pair is reachable via nx.has_path().

plot_cost_distributions(edges, output_dir)
    Save degree histogram, c1/c2 histograms, and c1-vs-c2 scatter plot.

visualize_meshcat(model, collision_model, visual_model, nodes, edges, q0)
    Show robot + scene + PRM overlay in MeshCat browser viewer.

run_all(G, edges, queries, output_dir, ...)
    Convenience wrapper that runs all checks in sequence.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple

import networkx as nx
import numpy as np


# ---------------------------------------------------------------------------
# 1. Connectivity check
# ---------------------------------------------------------------------------

def check_connectivity(G: nx.Graph, warn_threshold: float = 0.80) -> dict:
    """
    Report connected-component statistics for *G*.

    Parameters
    ----------
    G : nx.Graph
    warn_threshold : float
        Fraction of nodes that must be in the LCC before a warning is printed.

    Returns
    -------
    info : dict
        Keys: n_components, lcc_size, lcc_fraction, isolated_nodes.
    """
    components = sorted(nx.connected_components(G), key=len, reverse=True)
    n = G.number_of_nodes()
    lcc_size = len(components[0]) if components else 0
    lcc_frac = lcc_size / n if n > 0 else 0.0
    isolated = sum(1 for c in components if len(c) == 1)

    print("[sanity] Connectivity")
    print(f"         nodes            : {n}")
    print(f"         edges            : {G.number_of_edges()}")
    print(f"         components       : {len(components)}")
    print(f"         LCC size         : {lcc_size}  ({lcc_frac:.1%})")
    print(f"         isolated nodes   : {isolated}")

    if lcc_frac < warn_threshold:
        print(
            f"[sanity] WARNING: LCC covers only {lcc_frac:.1%} of nodes "
            f"(threshold {warn_threshold:.0%}). "
            "Consider increasing r / k or N."
        )

    return {
        "n_components": len(components),
        "lcc_size": lcc_size,
        "lcc_fraction": lcc_frac,
        "isolated_nodes": isolated,
    }


# ---------------------------------------------------------------------------
# 2. Distribution statistics
# ---------------------------------------------------------------------------

def print_statistics(
    G: nx.Graph,
    edges: List[Tuple[int, int, float, float]],
) -> dict:
    """
    Print degree and cost distribution statistics.

    Parameters
    ----------
    G : nx.Graph
    edges : list of (i, j, c1, c2)

    Returns
    -------
    stats : dict
        Keys: avg_degree, c1_mean/std/min/max, c2_mean/std/min/max, c1c2_corr.
    """
    degrees = [d for _, d in G.degree()]
    avg_degree = float(np.mean(degrees)) if degrees else 0.0

    if edges:
        c1_arr = np.array([e[2] for e in edges])
        c2_arr = np.array([e[3] for e in edges])
        corr = float(np.corrcoef(c1_arr, c2_arr)[0, 1]) if len(c1_arr) > 1 else float("nan")
    else:
        c1_arr = c2_arr = np.array([])
        corr = float("nan")

    def _fmt(arr):
        if len(arr) == 0:
            return {"mean": None, "std": None, "min": None, "max": None}
        return {
            "mean": float(np.mean(arr)),
            "std":  float(np.std(arr)),
            "min":  float(np.min(arr)),
            "max":  float(np.max(arr)),
        }

    c1_stats = _fmt(c1_arr)
    c2_stats = _fmt(c2_arr)

    print("[sanity] Statistics")
    print(f"         avg degree       : {avg_degree:.2f}")
    print(f"         c1  mean±std     : {c1_stats['mean']:.4f} ± {c1_stats['std']:.4f}")
    print(f"         c1  [min, max]   : [{c1_stats['min']:.4f}, {c1_stats['max']:.4f}]")
    print(f"         c2  mean±std     : {c2_stats['mean']:.4f} ± {c2_stats['std']:.4f}")
    print(f"         c2  [min, max]   : [{c2_stats['min']:.4f}, {c2_stats['max']:.4f}]")
    print(f"         c1-c2 corr       : {corr:.4f}")

    return {
        "avg_degree": avg_degree,
        "c1": c1_stats,
        "c2": c2_stats,
        "c1c2_corr": corr,
    }


# ---------------------------------------------------------------------------
# 3. Query validation
# ---------------------------------------------------------------------------

def validate_queries(
    G: nx.Graph,
    queries: List[Tuple[int, int]],
    n_sample: int = 5,
) -> bool:
    """
    Verify that every query pair (s, t) is reachable in G, and run
    nx.shortest_path for a small sample to confirm path finding works.

    Parameters
    ----------
    G : nx.Graph
    queries : list of (source_id, target_id)
    n_sample : int
        Number of queries to run shortest-path on (as a deeper check).

    Returns
    -------
    bool — True if all checks pass.
    """
    print(f"[sanity] Validating {len(queries)} queries ...")
    all_ok = True

    for s, t in queries:
        if not G.has_node(s) or not G.has_node(t):
            print(f"         ERROR: node {s} or {t} not in graph")
            all_ok = False
        elif not nx.has_path(G, s, t):
            print(f"         ERROR: no path between {s} and {t}")
            all_ok = False

    if all_ok:
        print(f"         All {len(queries)} pairs reachable.")

    # Deeper check: run actual shortest-path on a sample
    sample = queries[:n_sample]
    print(f"[sanity] Shortest-path sample ({len(sample)} queries):")
    for s, t in sample:
        try:
            p_c1 = nx.shortest_path(G, s, t, weight="c1")
            p_c2 = nx.shortest_path(G, s, t, weight="c2")
            len_c1 = sum(
                G[p_c1[i]][p_c1[i + 1]]["c1"] for i in range(len(p_c1) - 1)
            )
            len_c2 = sum(
                G[p_c2[i]][p_c2[i + 1]]["c2"] for i in range(len(p_c2) - 1)
            )
            print(
                f"         ({s:5d} → {t:5d})  "
                f"c1-path: {len(p_c1)-1} hops, cost={len_c1:.4f}  |  "
                f"c2-path: {len(p_c2)-1} hops, cost={len_c2:.4f}"
            )
        except nx.NetworkXNoPath:
            print(f"         ERROR: nx.shortest_path raised NoPath for ({s}, {t})")
            all_ok = False

    return all_ok


# ---------------------------------------------------------------------------
# 4. Matplotlib cost plots
# ---------------------------------------------------------------------------

def plot_cost_distributions(
    G: nx.Graph,
    edges: List[Tuple[int, int, float, float]],
    output_dir: str,
) -> None:
    """
    Save four plots to <output_dir>/plots/:
      - degree_histogram.png
      - c1_histogram.png
      - c2_histogram.png
      - c1_vs_c2_scatter.png

    Parameters
    ----------
    G : nx.Graph
    edges : list of (i, j, c1, c2)
    output_dir : str or Path
    """
    try:
        import matplotlib
        matplotlib.use("Agg")  # non-interactive backend
        import matplotlib.pyplot as plt
    except ImportError:
        print("[sanity] matplotlib not available — skipping plots.")
        return

    plots_dir = Path(output_dir) / "plots"
    plots_dir.mkdir(parents=True, exist_ok=True)

    # --- Degree histogram ---
    deg_hist = nx.degree_histogram(G)
    fig, ax = plt.subplots()
    ax.bar(range(len(deg_hist)), deg_hist, color="steelblue")
    ax.set_xlabel("Degree")
    ax.set_ylabel("Count")
    ax.set_title("Node Degree Histogram")
    fig.tight_layout()
    fig.savefig(plots_dir / "degree_histogram.png", dpi=150)
    plt.close(fig)

    if not edges:
        print("[sanity] No edges — skipping cost plots.")
        return

    c1_arr = np.array([e[2] for e in edges])
    c2_arr = np.array([e[3] for e in edges])

    # --- c1 histogram ---
    fig, ax = plt.subplots()
    ax.hist(c1_arr, bins=50, color="steelblue", edgecolor="none")
    ax.set_xlabel("c1 (joint-space path length)")
    ax.set_ylabel("Count")
    ax.set_title("c1 Distribution")
    fig.tight_layout()
    fig.savefig(plots_dir / "c1_histogram.png", dpi=150)
    plt.close(fig)

    # --- c2 histogram ---
    fig, ax = plt.subplots()
    ax.hist(c2_arr, bins=50, color="darkorange", edgecolor="none")
    ax.set_xlabel("c2 (CHOMP clearance cost)")
    ax.set_ylabel("Count")
    ax.set_title("c2 Distribution")
    fig.tight_layout()
    fig.savefig(plots_dir / "c2_histogram.png", dpi=150)
    plt.close(fig)

    # --- c1 vs c2 scatter ---
    fig, ax = plt.subplots()
    ax.scatter(c1_arr, c2_arr, s=4, alpha=0.4, color="teal")
    ax.set_xlabel("c1 (joint-space path length)")
    ax.set_ylabel("c2 (CHOMP clearance cost)")
    ax.set_title("c1 vs c2 — Edge Cost Trade-off")
    fig.tight_layout()
    fig.savefig(plots_dir / "c1_vs_c2_scatter.png", dpi=150)
    plt.close(fig)

    print(f"[sanity] Plots saved to {plots_dir}")


# ---------------------------------------------------------------------------
# 5. MeshCat visualisation
# ---------------------------------------------------------------------------

def visualize_meshcat(
    model,
    collision_model,
    visual_model,
    nodes: np.ndarray,
    edges: List[Tuple[int, int, float, float]],
    q0: np.ndarray,
    highlight_query: Optional[Tuple[int, int]] = None,
    open_browser: bool = True,
) -> None:
    """
    Display the robot, scene obstacles, and PRM roadmap in MeshCat.

    Robot is shown at home config q0. PRM nodes are rendered as small
    spheres at their end-effector positions; edges as line segments.
    If *highlight_query* is given, the c1-shortest path between that
    pair is highlighted in red.

    Parameters
    ----------
    model, collision_model, visual_model : pinocchio model objects
    nodes : np.ndarray, shape (N, nq)
    edges : list of (i, j, c1, c2)
    q0 : np.ndarray — home configuration
    highlight_query : (source_id, target_id) or None
    open_browser : bool — whether to open a browser tab automatically
    """
    try:
        from pinocchio.visualize import MeshcatVisualizer
        import pinocchio as pin
    except ImportError:
        print("[sanity] pinocchio MeshcatVisualizer not available — skipping.")
        return

    try:
        import meshcat.geometry as mg
        import meshcat.transformations as mt
    except ImportError:
        # meshcat extras not installed — basic display only
        mg = None

    viz = MeshcatVisualizer(model, collision_model, visual_model)
    try:
        viz.initViewer(open=open_browser)
    except Exception as e:
        print(f"[sanity] MeshCat init failed: {e}")
        return

    viz.loadViewerModel()
    viz.displayCollisions(True)
    viz.display(q0)
    print(f"[sanity] MeshCat viewer started. Open your browser to view.")

    if mg is None:
        print("[sanity] meshcat package not available — node/edge overlay skipped.")
        return

    # Compute FK end-effector positions for each node
    data = model.createData()
    ee_frame = model.getFrameId("panda_hand") if model.existFrame("panda_hand") else model.nframes - 1

    node_positions = []
    for q in nodes:
        pin.framesForwardKinematics(model, data, q)
        pos = data.oMf[ee_frame].translation.copy()
        node_positions.append(pos)

    # Render nodes as small spheres
    for idx, pos in enumerate(node_positions):
        sphere = mg.Sphere(0.008)
        mat = mg.MeshLambertMaterial(color=0x2196F3, opacity=0.6)
        T = mt.translation_matrix(pos)
        viz.viewer[f"prm/nodes/{idx}"].set_object(sphere, mat)
        viz.viewer[f"prm/nodes/{idx}"].set_transform(T)

    # Render edges as line segments
    for i, j, _, _ in edges:
        p_i = node_positions[i]
        p_j = node_positions[j]
        pts = np.array([p_i, p_j]).T  # shape (3, 2)
        line = mg.Line(mg.PointsGeometry(pts), mg.LineBasicMaterial(color=0xBBBBBB, linewidth=1))
        viz.viewer[f"prm/edges/{i}_{j}"].set_object(line)

    # Highlight shortest c1-path if requested
    if highlight_query is not None:
        from panda_benchmark.export import build_graph
        G = build_graph(nodes, edges)
        s, t = highlight_query
        try:
            path = nx.shortest_path(G, s, t, weight="c1")
            for step in range(len(path) - 1):
                pi = node_positions[path[step]]
                pj = node_positions[path[step + 1]]
                pts = np.array([pi, pj]).T
                line = mg.Line(
                    mg.PointsGeometry(pts),
                    mg.LineBasicMaterial(color=0xFF1744, linewidth=3),
                )
                viz.viewer[f"prm/highlight/{step}"].set_object(line)
            print(f"[sanity] Highlighted c1-shortest path: {s} → {t} ({len(path)-1} hops)")
        except nx.NetworkXNoPath:
            print(f"[sanity] No path found for highlight query ({s}, {t})")


# ---------------------------------------------------------------------------
# 6. Convenience wrapper
# ---------------------------------------------------------------------------

def run_all(
    G: nx.Graph,
    edges: List[Tuple[int, int, float, float]],
    queries: List[Tuple[int, int]],
    output_dir: str,
    nodes: Optional[np.ndarray] = None,
    model=None,
    collision_model=None,
    visual_model=None,
    q0: Optional[np.ndarray] = None,
    visualize: bool = False,
    plots: bool = True,
    warn_threshold: float = 0.80,
) -> dict:
    """
    Run all sanity checks in sequence and return a summary dict.

    Parameters
    ----------
    G : nx.Graph
    edges : list of (i, j, c1, c2)
    queries : list of (source_id, target_id)
    output_dir : str
    nodes : np.ndarray or None — required only if visualize=True
    model, collision_model, visual_model : required only if visualize=True
    q0 : np.ndarray or None — required only if visualize=True
    visualize : bool — launch MeshCat viewer
    plots : bool — save matplotlib plots
    warn_threshold : float — LCC fraction below which a warning is printed

    Returns
    -------
    summary : dict with keys 'connectivity', 'statistics', 'queries_ok'
    """
    print("\n" + "=" * 60)
    print(" SANITY CHECKS")
    print("=" * 60)

    conn = check_connectivity(G, warn_threshold=warn_threshold)
    print()
    stats = print_statistics(G, edges)
    print()
    queries_ok = validate_queries(G, queries)

    if plots:
        print()
        plot_cost_distributions(G, edges, output_dir)

    if visualize and nodes is not None and model is not None:
        print()
        highlight = queries[0] if queries else None
        visualize_meshcat(
            model, collision_model, visual_model,
            nodes, edges, q0,
            highlight_query=highlight,
        )

    print("=" * 60 + "\n")

    return {
        "connectivity": conn,
        "statistics": stats,
        "queries_ok": queries_ok,
    }

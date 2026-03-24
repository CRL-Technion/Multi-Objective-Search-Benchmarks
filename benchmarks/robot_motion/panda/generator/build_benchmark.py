#!/usr/bin/env python3
"""
build_benchmark.py — CLI entry point for the Panda PRM/RRG benchmark builder.

Usage examples
--------------
# Radius-based PRM, tabletop scene, 2000 nodes
python build_benchmark.py --algo prm --mode radius --scene tabletop --N 2000 --r 1.0 --seed 42

# k-nearest PRM, narrow passage scene, 1000 nodes, 4 parallel workers
python build_benchmark.py --algo prm --mode knn --scene narrow_passage --N 1000 --k 10 --seed 42 --n_jobs 4

# Override output directory
python build_benchmark.py --algo prm --mode radius --scene tabletop --N 500 --r 1.0 --output_dir /tmp/test_run

Full argument list
------------------
--algo        prm                  roadmap algorithm: "prm" (default); "rrg" = Phase 8 (future)
--mode        radius               PRM connection mode: "radius" (default) or "knn"
--scene       tabletop             obstacle scene: "tabletop" or "narrow_passage"
--N           2000                 number of valid nodes to sample
--r           1.0                  connection radius (used when --mode radius)
--k           10                   number of nearest neighbours (used when --mode knn)
--seed        42                   RNG seed
--dq_step     0.02                 max per-joint interpolation step (radians)
--epsilon     0.05                 CHOMP influence distance (metres)
--delta_s     normalized           arc-length weighting: "normalized" or "uniform"
--n_queries   50                   number of (s,t) query pairs to generate
--n_jobs      1                    parallel workers for edge building (-1 = all cores)
--output_dir  (auto-derived)       override the canonical output directory
--no_plots                         skip matplotlib plots
--visualize                        launch MeshCat viewer after building
"""

import argparse
import copy
import json
import sys
import time
from pathlib import Path


def parse_args():
    p = argparse.ArgumentParser(
        description="Build a bi-objective Panda PRM/RRG benchmark.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--algo",       default="prm",        choices=["prm", "rrg"],
                   help="Roadmap algorithm: prm or rrg.")
    p.add_argument("--mode",       default="radius",     choices=["radius", "knn"],
                   help="PRM connection mode.")
    p.add_argument("--scene",      default="tabletop",   choices=["tabletop", "tabletop_v2", "tabletop_v3", "tabletop_v4", "tabletop_v5", "tabletop_v6", "narrow_passage"],
                   help="Obstacle scene.")
    p.add_argument("--N",          default=2000,         type=int,
                   help="Number of valid nodes to sample.")
    p.add_argument("--r",          default=1.0,          type=float,
                   help="Connection radius in joint space (used when --mode radius).")
    p.add_argument("--k",          default=10,           type=int,
                   help="Number of nearest neighbours (used when --mode knn).")
    p.add_argument("--seed",       default=42,           type=int,
                   help="RNG seed.")
    p.add_argument("--dq_step",    default=0.02,         type=float,
                   help="Max per-joint interpolation step (radians).")
    p.add_argument("--epsilon",    default=0.05,         type=float,
                   help="CHOMP influence distance (metres).")
    p.add_argument("--delta_s",    default="normalized", choices=["normalized", "uniform"],
                   help="Arc-length weighting mode for c2.")
    p.add_argument("--n_queries",  default=50,           type=int,
                   help="Number of (s,t) query pairs to generate.")
    p.add_argument("--n_jobs",     default=1,            type=int,
                   help="Parallel workers for edge building (-1 = all cores).")
    p.add_argument("--planning_time", default=60.0,     type=float,
                   help="OMPL planning time budget in seconds (RRG only).")
    p.add_argument("--output_dir", default=None,
                   help="Override auto-derived output directory.")
    p.add_argument("--no_plots",   action="store_true",
                   help="Skip matplotlib plots.")
    p.add_argument("--visualize",  action="store_true",
                   help="Launch MeshCat viewer after building.")
    p.add_argument("--multi_objective", action="store_true",
                   help="Use per-link clearance objectives (c1 + 7 link clearances) instead of aggregated clearance.")
    return p.parse_args()


def build_meta(args, n_nodes: int, n_edges: int) -> dict:
    # Determine objectives based on multi_objective flag
    if args.multi_objective:
        # 8 objectives: c1 (path length) + c2...c8 (per-link CHOMP potentials)
        objectives = ["path_length"] + [f"link_{i}_chomp_cost" for i in range(1, 8)]
        optimization = ["minimize"] * 8  # All minimize (lower CHOMP potential = safer)
    else:
        # 2 objectives: c1 (path length) + c2 (aggregated clearance)
        objectives = ["joint_length", "chomp_clearance_cost"]
        optimization = ["minimize", "minimize"]

    meta = {
        "robot":         "panda",
        "algo":          args.algo,
        "scene":         args.scene,
        "N":             args.N,
        "seed":          args.seed,
        "dq_step":       args.dq_step,
        "epsilon":       args.epsilon,
        "delta_s_mode":  args.delta_s,
        "n_queries":     args.n_queries,
        "multi_objective": args.multi_objective,
        "objectives":    objectives,
        "optimization":  optimization,
        "pareto_fronts": "not_included",
        "n_nodes":       n_nodes,
        "n_edges":       n_edges,
    }

    if args.algo == "prm":
        meta["prm_mode"] = args.mode
        if args.mode == "radius":
            meta["r"] = args.r
        else:
            meta["k"] = args.k
    elif args.algo == "rrg":
        meta["r"] = args.r
        meta["planning_time"] = args.planning_time
        try:
            from ompl import __version__ as ompl_version
            meta["ompl_version"] = ompl_version
        except (ImportError, AttributeError):
            meta["ompl_version"] = "unknown"

    return meta


def main():
    args = parse_args()
    t_start = time.time()

    # ------------------------------------------------------------------
    # Step 1: Load robot
    # ------------------------------------------------------------------
    print("[build] Loading Panda robot ...")
    from panda_benchmark.robot import load_robot, build_scene_geometry

    model, collision_model, visual_model, q0, srdf_path = load_robot()

    # ------------------------------------------------------------------
    # Step 2: Build scene geometry (deep-copy so model stays reusable)
    # ------------------------------------------------------------------
    print(f"[build] Building scene: {args.scene}")
    cm = copy.deepcopy(collision_model)
    build_scene_geometry(args.scene, cm, model, srdf_path)

    # ------------------------------------------------------------------
    # Step 3: Sample valid configurations (PRM only)
    # ------------------------------------------------------------------
    # RRG samples its own nodes incrementally
    if args.algo == "prm":
        print(f"[build] Sampling {args.N} valid configurations (seed={args.seed}) ...")
        from panda_benchmark.roadmap.prm import sample_valid_configs, sample_valid_configs_taskspace, sample_valid_configs_taskspace_weighted

        # tabletop_v2/v3/v4: use task-space constrained IK sampling so that all
        # end-effector positions land in the table work area.
        TASKSPACE_SCENES = {
            "tabletop_v2": {
                "x": (0.30, 0.90),   # table spans x=0.30–1.00; keep EE reachable
                "y": (-0.45, 0.45),  # lateral range of wider table
                "z": (0.40, 0.75),   # above table surface (0.40), below full reach
            },
            "tabletop_v3": {
                "x": (0.25, 1.05),   # extended beyond table (table: x=0.30–1.00)
                "y": (-0.55, 0.55),  # extended lateral range (table: y=±0.50)
                "z": (0.35, 0.85),   # extended vertical range (table surface: 0.40)
            },
            "tabletop_v4": {
                "x": (0.25, 1.05),   # extended beyond table (table: x=0.30–1.00)
                "y": (-0.75, 0.75),  # wider lateral range (table: y=±0.70)
                "z": (0.05, 0.68),   # low table (0.10) to below shelf (0.70)
            },
            "tabletop_v5": {
                "x": (0.25, 1.05),   # extended beyond table (table: x=0.30–1.00)
                "y": (-0.75, 0.75),  # wider lateral range (table: y=±0.70)
                "z": (0.05, 0.68),   # low table (0.10) to below shelf (0.70)
            },
        }

        # tabletop_v6: L-shaped dual-table with weighted multi-region sampling
        WEIGHTED_TASKSPACE_SCENES = {
            "tabletop_v6": [
                {
                    "box": None,             # unrestricted C-space sampling
                    "weight": 0.35,          # 35% from all possible configurations
                },
                {
                    "box": {
                        "x": (0.35, 1.05),   # big table (horizontal, extends in +x)
                        "y": (-0.90, 0.10),  # big table lateral range
                        "z": (0.05, 0.68),   # table surface to below shelf
                    },
                    "weight": 0.35,          # 35% from big table
                },
                {
                    "box": {
                        "x": (0.00, 0.50),   # small table (vertical, extends in +y)
                        "y": (0.30, 1.00),   # small table lateral range
                        "z": (0.05, 0.68),   # table surface to below shelf
                    },
                    "weight": 0.30,          # 30% from small table
                },
            ],
        }

        if args.scene in WEIGHTED_TASKSPACE_SCENES:
            regions = WEIGHTED_TASKSPACE_SCENES[args.scene]
            print(f"[build] Using weighted multi-region sampler")
            for idx, region in enumerate(regions):
                region_type = "C-space (unrestricted)" if region['box'] is None else f"task-space {region['box']}"
                print(f"        Region {idx}: weight={region['weight']:.0%}, {region_type}")
            nodes = sample_valid_configs_taskspace_weighted(
                args.N, model, cm, regions=regions, seed=args.seed
            )
        elif args.scene in TASKSPACE_SCENES:
            ee_box = TASKSPACE_SCENES[args.scene]
            print(f"[build] Using task-space IK sampler (EE box: {ee_box})")
            nodes = sample_valid_configs_taskspace(
                args.N, model, cm, ee_box=ee_box, seed=args.seed
            )
        else:
            nodes = sample_valid_configs(args.N, model, cm, seed=args.seed)

    # ------------------------------------------------------------------
    # Step 4: Build roadmap
    # ------------------------------------------------------------------
    if args.algo == "prm":
        from panda_benchmark.roadmap.prm import build_prm

        print(
            f"[build] Building PRM (mode={args.mode}, "
            + (f"r={args.r}" if args.mode == "radius" else f"k={args.k}")
            + f", n_jobs={args.n_jobs}) ..."
        )
        edges = build_prm(
            nodes, model, cm,
            mode=args.mode,
            r=args.r,
            k=args.k,
            epsilon=args.epsilon,
            dq_step=args.dq_step,
            delta_s_mode=args.delta_s,
            n_jobs=args.n_jobs,
            multi_objective=args.multi_objective,
        )
    elif args.algo == "rrg":
        from panda_benchmark.roadmap.rrg import build_rrg

        # Check if scene uses task-space sampling
        TASKSPACE_SCENES = {
            "tabletop_v2": {
                "x": (0.30, 0.90),   # table spans x=0.30–1.00; keep EE reachable
                "y": (-0.45, 0.45),  # lateral range of wider table
                "z": (0.40, 0.75),   # above table surface (0.40), below full reach
            },
            "tabletop_v3": {
                "x": (0.25, 1.05),   # extended beyond table (table: x=0.30–1.00)
                "y": (-0.55, 0.55),  # extended lateral range (table: y=±0.50)
                "z": (0.35, 0.85),   # extended vertical range (table surface: 0.40)
            },
            "tabletop_v4": {
                "x": (0.25, 1.05),   # extended beyond table (table: x=0.30–1.00)
                "y": (-0.75, 0.75),  # wider lateral range (table: y=±0.70)
                "z": (0.05, 0.68),   # low table (0.10) to below shelf (0.70)
            },
            "tabletop_v5": {
                "x": (0.25, 1.05),   # extended beyond table (table: x=0.30–1.00)
                "y": (-0.75, 0.75),  # wider lateral range (table: y=±0.70)
                "z": (0.05, 0.68),   # low table (0.10) to below shelf (0.70)
            },
            "tabletop_v6": {
                "x": (0.00, 1.10),   # L-shaped dual table workspace
                "y": (-0.95, 1.05),  # covers both tables
                "z": (0.05, 0.68),   # low table to below shelf
            },
        }

        ee_box = TASKSPACE_SCENES.get(args.scene, None)
        if ee_box is not None:
            print(f"[build] Building RRG (target N={args.N}, r={args.r}, task-space IK sampling, n_jobs={args.n_jobs}) ...")
        else:
            print(f"[build] Building RRG (target N={args.N}, r={args.r}, n_jobs={args.n_jobs}) ...")

        # RRG samples and builds incrementally, returns both nodes and edges
        nodes, edges = build_rrg(
            args.N, model, cm,
            r=args.r,
            epsilon=args.epsilon,
            dq_step=args.dq_step,
            delta_s_mode=args.delta_s,
            n_jobs=args.n_jobs,
            seed=args.seed,
            ee_box=ee_box,
            multi_objective=args.multi_objective,
        )
    else:
        print(f"[build] ERROR: algo '{args.algo}' not yet implemented.", file=sys.stderr)
        sys.exit(1)

    # ------------------------------------------------------------------
    # Step 5: Resolve output directory
    # ------------------------------------------------------------------
    from panda_benchmark.export import make_output_dir, export_graph, build_graph, generate_queries

    if args.output_dir is None:
        if args.algo == "rrg":
            output_dir = make_output_dir(
                algo=args.algo,
                scene=args.scene,
                N=args.N,
                r=args.r,
                seed=args.seed,
                multi_objective=args.multi_objective,
            )
        else:  # prm
            output_dir = make_output_dir(
                algo=args.algo,
                scene=args.scene,
                N=args.N,
                mode=args.mode,
                r=args.r if args.mode == "radius" else None,
                k=args.k if args.mode == "knn" else None,
                seed=args.seed,
                multi_objective=args.multi_objective,
            )
    else:
        output_dir = args.output_dir

    print(f"[build] Output directory: {output_dir}")

    # ------------------------------------------------------------------
    # Step 6: Export graph files
    # ------------------------------------------------------------------
    meta = build_meta(args, n_nodes=len(nodes), n_edges=len(edges))
    export_graph(nodes, edges, meta, output_dir)

    # ------------------------------------------------------------------
    # Step 7: Build NetworkX graph (reused by queries + sanity checks)
    # ------------------------------------------------------------------
    G = build_graph(nodes, edges)

    # ------------------------------------------------------------------
    # Step 8: Generate queries
    # ------------------------------------------------------------------
    print(f"[build] Generating {args.n_queries} queries ...")
    queries = generate_queries(G, output_dir, n_queries=args.n_queries, seed=args.seed)

    # ------------------------------------------------------------------
    # Step 9: Sanity checks
    # ------------------------------------------------------------------
    from panda_benchmark.sanity import run_all

    summary = run_all(
        G=G,
        edges=edges,
        queries=queries,
        output_dir=output_dir,
        nodes=nodes,
        model=model,
        collision_model=cm,
        visual_model=visual_model,
        q0=q0,
        visualize=args.visualize,
        plots=not args.no_plots,
    )

    # ------------------------------------------------------------------
    # Step 10: Update meta.json with sanity stats
    # ------------------------------------------------------------------
    meta_path = Path(output_dir) / "meta.json"
    with open(meta_path) as f:
        meta_saved = json.load(f)

    meta_saved["sanity"] = {
        "connectivity": summary["connectivity"],
        "statistics":   summary["statistics"],
        "queries_ok":   summary["queries_ok"],
    }
    with open(meta_path, "w") as f:
        json.dump(meta_saved, f, indent=2)

    # ------------------------------------------------------------------
    # Done
    # ------------------------------------------------------------------
    elapsed = time.time() - t_start
    print(f"[build] Done in {elapsed:.1f}s")
    print(f"[build] Benchmark written to: {Path(output_dir).resolve()}")


if __name__ == "__main__":
    main()

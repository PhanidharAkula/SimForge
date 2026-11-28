"""Demand robustness (T-ITS revision, E8): levels, draws and folders shared by the E8 analysis scripts.

Draws 43-46 are the E8 runs in ~/simforge_e8_runs/runs, engine seed 42 only. Draw 42 is the sweep's bundles. Since the route checks
found moves of the new draws missing from the sweep's city nets, SUMO runs every draw, draw 42 included, on the design's fallback
nets (one per city from all five draws' routes), so SUMO's draw-42 runs are E8's too; MATSim's draw-42 runs are the sweep's (E1's for
la_50k), because MATSim's network does not depend on the routes. The sweep's own results, on its nets, give the spread across engine
seeds. LA's 50k level of draw 42 is the la_50k tier, which the sweep used as that level.
"""
import os
from pathlib import Path

HOME = Path.home()
W = HOME / "simforge_e8_runs"
# E8_A and E8_RUNS replace the analysis and runs folders, only to test the scripts on stand-in data
A = Path(os.environ.get("E8_A", W / "analysis"))
RUNS = Path(os.environ.get("E8_RUNS", W / "runs"))
SWEEP = HOME / "simforge_sweep_runs"
SWEEP_R = SWEEP / "analysis" / "results"
REV2 = HOME / "simforge_rev2_runs" / "runs"
NETWORKS = {"la": (10, [10, 50, 100]), "chicago": (15, [10, 50, 100, 300]), "nyc": (20, [10, 50, 100, 300])}
DRAWS = [42, 43, 44, 45, 46]
NEW_DRAWS = DRAWS[1:]
END_30, END_10 = 108000, 36000
WINDOWS = {"30:00": END_30, "original": END_10}  # "original" is the 10:00 window, as in the sweep
# (row, SUMO config, MATSim config); C1 reuses MATSim's B0, as in E1 and the sweep
ROWS = [("B0", "ladder_B0_sumo", "ladder_B0_matsim"), ("C1", "ladder_C1_sumo", "ladder_B0_matsim"), ("C2", "ladder_C2_sumo", "ladder_C2_matsim")]
COMPARISON = {"B0": "B0 baseline", "C1": "C1 speed variation off", "C2": "C2 + same capacity"}
ROW_OF = {v: k for k, v in COMPARISON.items()}
LEVELS = [(c, k) for c, (_, ks) in NETWORKS.items() for k in ks]


def scen(city, k, draw):
    radius = NETWORKS[city][0]
    if draw == 42:
        return "la_50k_car" if (city, k) == ("la", 50) else f"sweep_{city}_r{radius}_{k:03d}k_car"
    return f"sweep_{city}_r{radius}_{k:03d}k_g{draw}_car"


NEW_SCENARIOS = [scen(c, k, d) for c, k in LEVELS for d in NEW_DRAWS]
LEVEL_OF = {scen(c, k, d): (c, k, d) for c, k in LEVELS for d in DRAWS}
ALL_SCENARIOS = [scen(c, k, d) for c, k in LEVELS for d in DRAWS]
SUMO_CONFIGS = ["ladder_B0_sumo", "ladder_C1_sumo", "ladder_C2_sumo"]
MATSIM_CONFIGS = ["ladder_B0_matsim", "ladder_C2_matsim"]


def sumo_run(cfg, s):
    """Every draw's SUMO run folder: E8's, on the fallback nets."""
    return RUNS / cfg / s


def matsim_run(cfg, s):
    """MATSim's run folder: E8's for draws 43-46, the sweep's for draw 42 (E1's for la_50k)."""
    if LEVEL_OF[s][2] != 42:
        return RUNS / cfg / s
    return (REV2 if s == "la_50k_car" else SWEEP / "runs") / cfg / s

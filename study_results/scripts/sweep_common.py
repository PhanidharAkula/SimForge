"""Fixed-network sweep (T-ITS revision, E2): levels, rows and run folders shared by the sweep's analysis scripts.

SUMO's sweep runs are the ones on one compiled net per network (~/simforge_sweep_runs/one_net), except LA 100k, Chicago 300k and NYC 10 km's 50k, which ran on their network's net in the main stage, and nyc_500k, which E1 ran on NYC's net. MATSim's runs are the main stage's, with E1's for la_50k and nyc_500k. nyc_500k's per-trip tables are E1's, extracted from the same runs. The main stage's SUMO runs on each level's own net (E1's for la_50k) are kept as a second result.
"""
from pathlib import Path

HOME = Path.home()
W = HOME / "simforge_sweep_runs"
A = W / "analysis"
REV2, REV3 = HOME / "simforge_rev2_runs/runs", HOME / "simforge_rev3_runs/runs"
E1_TABLES = HOME / "simforge_rev3_runs/e1_step4"
E1_PARTIAL, E1_LONG = HOME / "simforge_rev3_runs/nyc500k_partial/out", HOME / "simforge_rev3_runs/long_C3a/out"
SWEEP_BUNDLES, E1_BUNDLES = HOME / "SimForge_sweep/scenarios", HOME / "SimForge_rev3/scenarios"

NETWORKS = {
    "la": ["sweep_la_r10_005k_car", "sweep_la_r10_010k_car", "sweep_la_r10_025k_car", "la_50k_car", "sweep_la_r10_075k_car", "sweep_la_r10_100k_car"],
    "chicago": [f"sweep_chicago_r15_{k:03d}k_car" for k in (5, 10, 25, 50, 75, 100, 200, 300)],
    "nyc": [f"sweep_nyc_r20_{k:03d}k_car" for k in (5, 10, 25, 50, 75, 100, 200, 300, 400)] + ["nyc_500k_car"],
    "nyc10": [f"sweep_nyc_r10_{k:03d}k_car" for k in (5, 10, 25, 50)],  # NYC at 10 km; 75k and 100k needed gravity trips, so dropped
}
LEVELS = [s for levels in NETWORKS.values() for s in levels]
NETWORK = {s: n for n, levels in NETWORKS.items() for s in levels}
FROM_E1 = "nyc_500k_car"
STAND_FROM_MAIN = {"sweep_la_r10_100k_car", "sweep_chicago_r15_300k_car", "sweep_nyc_r10_050k_car"}
NO_LEVELNET = set(NETWORKS["nyc10"])  # NYC at 10 km ran on one network only, so it has no level-net result
CUT = ["sweep_chicago_r15_300k_car", "sweep_nyc_r20_400k_car"]  # SUMO C3a stopped at its 12-hour limit, so 10:00 only
SUMO_CONFIGS = ["ladder_B0_sumo", "ladder_C1_sumo", "ladder_C2_sumo", "ladder_C3a_sumo"]
MATSIM_CONFIGS = ["ladder_B0_matsim", "ladder_C2_matsim", "ladder_C3b_matsim", "ladder_C3a_matsim"]
SEEDS = [42, 43, 44, 45, 46]
END_30, END_10 = 108000, 36000
# (row, SUMO config, MATSim config, kind, reference row), the E1 ladder without its alone rows
ROWS = [("B0", "ladder_B0_sumo", "ladder_B0_matsim", "baseline", None),
        ("C1", "ladder_C1_sumo", "ladder_B0_matsim", "cumulative", "B0"),
        ("C2", "ladder_C2_sumo", "ladder_C2_matsim", "cumulative", "C1"),
        ("C3a", "ladder_C3a_sumo", "ladder_C3a_matsim", "cumulative", "C2"),
        ("C3b", "ladder_C2_sumo", "ladder_C3b_matsim", "cumulative", "C2")]
COMPARISON = {"B0": "B0 baseline", "C1": "C1 speed variation off", "C2": "C2 + same capacity", "C3a": "C3a + stuck rule off", "C3b": "C3b + stuck rule 300 s"}


def trips_of(scen):
    k = scen.split("_")[-2] if scen.startswith("sweep_") else scen.split("_")[1]
    return int(k[:-1]) * 1000


def sumo_run(cfg, scen):
    """The SUMO run folder (one net per network) of a level other than nyc_500k."""
    return (W / "runs" if scen in STAND_FROM_MAIN else W / "one_net/runs") / cfg / scen


def sumo_levelnet_run(cfg, scen):
    return (REV3 if scen == "la_50k_car" else W / "runs") / cfg / scen


def matsim_run(cfg, scen):
    return (REV2 if scen == "la_50k_car" else W / "runs") / cfg / scen


def demand_csv(scen):
    return (E1_BUNDLES if scen == FROM_E1 else SWEEP_BUNDLES) / scen / "demand.csv"

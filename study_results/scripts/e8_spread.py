"""Demand robustness (T-ITS revision, E8), analysis step 2: the spread across the five demand draws, beside the spread across the
sweep's five engine seeds, and the readings fixed in the design (../demand_robustness_design_2026-11-28.md).

pandas only, in the container. Usage: python e8_spread.py <report.txt>
Reads:
  draws 42-46   ~/simforge_e8_runs/analysis/results/per_seed.csv and results/ladder/ladder_per_seed.csv (e8_tables.py), engine
                seed 42; SUMO on the fallback nets for every draw
  engine seeds  the sweep's results/per_seed.csv and results/ladder/ladder_per_seed.csv, seeds 42-46 on draw 42, and its
                per_engine.csv (R over the five seeds), on the sweep's own nets
  net change    draw 42 on the fallback nets against the sweep's seed-42 run of draw 42 on its own nets
  load          the over-capacity share from ~/simforge_e8_runs/runs/route_checks_e8.csv (draws 43-46) and the sweep's
                ~/simforge_sweep_runs/runs/route_checks.csv (draw 42), the same measure
  shared trips  each draw's trips also in draw 42 at the level, by origin, destination, departure, mode, source and purpose
                (the bundle checks' key)
Writes, under ~/simforge_e8_runs/analysis/results:
  draws.csv     one row per level, row, window and draw
  spread.csv    one row per level, row and window: min, max, range and R = 1 - sigma/mu (sigma with ddof 1, as E1) over the five
                draws, beside the same over the sweep's five engine seeds on draw 42
Measures: the corrected ratio on the trips both engines complete (metrics.py, the sweep figure's ratio); completion; each engine's
mean travel time over its own completed trips; the gap on the fixed set of trips finished in every settings row (ladder.py's
"settings" set), as a percentage of MATSim's corrected mean, which is the sweep text's light-demand gap.
"""
import collections, csv, sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from e8_common import A, DRAWS, HOME, LEVEL_OF, LEVELS, NEW_DRAWS, RUNS, SWEEP, SWEEP_R, ROW_OF, scen  # noqa: E402


R = A / "results"
KEEP = ["sumo_completion", "matsim_completion", "matched", "ratio", "ratio_corr", "alltrips_sumo_mean", "alltrips_matsim_mean", "ratio_alltrips"]
SETTINGS = ["B0", "C1", "C2"]


def demand_key(path):
    with open(path, newline="") as f:
        return collections.Counter((r["origin_node_id"], r["destination_node_id"], r["departure_time_s"], r["mode"], r["dest_source"], r["purpose"])
                                   for r in csv.DictReader(f))


def rel(x):
    x = np.asarray(x, dtype=float)
    return 1 - x.std(ddof=1) / x.mean() if len(x) > 1 else np.nan


def main():
    report = Path(sys.argv[1])
    lines = []

    # per_seed and ladder rows: all five draws from E8; the engine seeds (and draw 42 on the sweep's nets) from the sweep
    e8 = pd.read_csv(R / "per_seed.csv")
    sw = pd.read_csv(SWEEP_R / "per_seed.csv")
    e8l = pd.read_csv(R / "ladder/ladder_per_seed.csv")
    swl = pd.read_csv(SWEEP_R / "ladder/ladder_per_seed.csv")
    sw_eng = pd.read_csv(SWEEP_R / "per_engine.csv")
    draw42 = {scen(c, k, 42) for c, k in LEVELS}
    sw = sw[sw["scenario"].isin(draw42) & sw["comparison"].map(ROW_OF).isin(SETTINGS)]
    swl = swl[swl["scenario"].isin(draw42) & swl["row"].isin(SETTINGS) & (swl["set"] == "settings")]
    e8l = e8l[e8l["set"] == "settings"]
    if (e8["seed"] != 42).any() or (e8l["seed"] != 42).any():
        raise SystemExit("E8 tables hold a seed other than 42")
    if "source" in sw and (sw["source"] != "main").any():
        raise SystemExit("sweep rows for B0, C1, C2 expected from main/ only")

    # load and shared trips
    load = {}
    for path in (RUNS / "route_checks_e8.csv", SWEEP / "runs/route_checks.csv"):
        with open(path) as f:
            for r in csv.DictReader(f):
                if r["scenario"] in LEVEL_OF:
                    load[r["scenario"]] = float(r["over_capacity_share"])
    shared = {}
    for c, k in LEVELS:
        ref = demand_key(HOME / "SimForge_sweep/scenarios" / scen(c, k, 42) / "demand.csv")
        n = sum(ref.values())
        shared[scen(c, k, 42)] = 1.0
        for d in NEW_DRAWS:
            new = demand_key(HOME / "SimForge_e8/scenarios" / scen(c, k, d) / "demand.csv")
            if sum(new.values()) != n:
                raise SystemExit(f"{scen(c, k, d)}: {sum(new.values())} trips, draw 42 has {n}")
            shared[scen(c, k, d)] = sum((new & ref).values()) / n
    missing_load = sorted(s for s in LEVEL_OF if s not in load)
    if missing_load:
        raise SystemExit(f"no load value for {missing_load}")

    # one row per level, row, window and draw
    rows = []
    for (c, k), d in ((lv, d) for lv in LEVELS for d in DRAWS):
        s = scen(c, k, d)
        src, srcl = e8, e8l
        for row in SETTINGS:
            for window in ("30:00", "original"):
                m = src[(src["scenario"] == s) & (src["comparison"].map(ROW_OF) == row) & (src["window"] == window)]
                lad = srcl[(srcl["scenario"] == s) & (srcl["row"] == row) & (srcl["window"] == window)]
                if len(m) != 1 or len(lad) != 1:
                    raise SystemExit(f"{s} {row} {window}: {len(m)} metrics rows and {len(lad)} ladder rows, expected one each")
                m, lad = m.iloc[0], lad.iloc[0]
                rows.append({"network": c, "level_k": k, "draw": d, "scenario": s, "row": row, "window": window, **{x: m[x] for x in KEEP},
                             "fixed_set_trips": lad["trips_in_set"], "fixed_set_gap_s": lad["gap_s"],
                             "fixed_set_gap_pct": 100 * lad["gap_s"] / lad["mean_matsim_corr"], "fixed_set_ratio_corr": lad["ratio_corr"],
                             "over_capacity_share": load[s], "trips_shared_with_draw42": shared[s]})
    draws = pd.DataFrame(rows)
    draws.to_csv(R / "draws.csv", index=False)

    # spread over the draws, beside the spread over the sweep's engine seeds on draw 42
    out = []
    for (c, k, row, window), g in draws.groupby(["network", "level_k", "row", "window"], sort=False):
        s42 = scen(c, k, 42)
        es = sw[(sw["scenario"] == s42) & (sw["comparison"].map(ROW_OF) == row) & (sw["window"] == window)]
        esl = swl[(swl["scenario"] == s42) & (swl["row"] == row) & (swl["window"] == window)]
        r = {"network": c, "level_k": k, "row": row, "window": window, "draws": len(g), "engine_seeds": len(es)}
        for col in ("ratio_corr", "alltrips_sumo_mean", "alltrips_matsim_mean", "sumo_completion", "matsim_completion", "fixed_set_gap_pct"):
            seeds = 100 * esl["gap_s"] / esl["mean_matsim_corr"] if col == "fixed_set_gap_pct" else es[col]
            for name, x in (("draws", g[col]), ("seeds", seeds)):
                r[f"{col}_{name}_min"], r[f"{col}_{name}_max"] = x.min(), x.max()
                r[f"{col}_{name}_range"] = x.max() - x.min()
                if col in ("ratio_corr", "alltrips_sumo_mean", "alltrips_matsim_mean"):
                    r[f"{col}_{name}_R"] = rel(x)
        for cfg, eng in (("ladder_" + row + "_sumo", "sumo"), ("ladder_" + ("B0" if row == "C1" else row) + "_matsim", "matsim")):
            e = sw_eng[(sw_eng["config"] == cfg) & (sw_eng["scenario"] == s42) & (sw_eng["window"] == window)]
            r[f"{eng}_R_engine_seeds_per_engine_csv"] = e["R"].iloc[0] if len(e) == 1 else np.nan
        own42 = g[g["draw"] == 42].iloc[0]
        sw42 = es[es["seed"] == 42]
        r["draw42_sweep_net_ratio_corr"] = sw42["ratio_corr"].iloc[0] if len(sw42) == 1 else np.nan
        r["draw42_net_change_ratio_corr"] = own42["ratio_corr"] - r["draw42_sweep_net_ratio_corr"]
        r["draw42_net_change_sumo_mean_pct"] = (100 * (own42["alltrips_sumo_mean"] / sw42["alltrips_sumo_mean"].iloc[0] - 1)
                                                if len(sw42) == 1 else np.nan)
        r["over_capacity_share_min"], r["over_capacity_share_max"] = g["over_capacity_share"].min(), g["over_capacity_share"].max()
        r["trips_shared_with_draw42_min"] = g.loc[g["draw"] != 42, "trips_shared_with_draw42"].min()
        r["trips_shared_with_draw42_max"] = g.loc[g["draw"] != 42, "trips_shared_with_draw42"].max()
        out.append(r)
    spread = pd.DataFrame(out)
    spread.to_csv(R / "spread.csv", index=False)

    # report
    def cell(c, k, row, window="30:00"):
        return draws[(draws["network"] == c) & (draws["level_k"] == k) & (draws["row"] == row) & (draws["window"] == window)].sort_values("draw")

    lines.append("E8 demand robustness: five draws (42 = the sweep's bundles) at engine seed 42, SUMO on the fallback nets for every draw;")
    lines.append("engine seeds = the sweep's 42-46 on draw 42, on the sweep's own nets")
    lines.append("")
    lines.append("Draw 42 on the fallback nets against the sweep's nets (seed 42): change in the corrected ratio and in SUMO's mean, 30:00")
    for _, sp in spread[spread["window"] == "30:00"].iterrows():
        lines.append(f"  {sp['network']} {sp['level_k']}k {sp['row']}: ratio {sp['draw42_sweep_net_ratio_corr']:.4f} -> "
                     f"{sp['draw42_sweep_net_ratio_corr'] + sp['draw42_net_change_ratio_corr']:.4f} ({sp['draw42_net_change_ratio_corr']:+.4f}); "
                     f"SUMO mean {sp['draw42_net_change_sumo_mean_pct']:+.2f}%")
    lines.append("")
    lines.append("Per level, C2, 30:00: corrected ratio by draw 42..46 | range over draws | range over engine seeds | load range | trips shared with draw 42")
    for c, k in LEVELS:
        g = cell(c, k, "C2")
        sp = spread[(spread["network"] == c) & (spread["level_k"] == k) & (spread["row"] == "C2") & (spread["window"] == "30:00")].iloc[0]
        lines.append(f"  {c} {k}k: {' '.join(f'{x:.3f}' for x in g['ratio_corr'])} | {sp['ratio_corr_draws_range']:.3f} | {sp['ratio_corr_seeds_range']:.3f} | "
                     f"{100 * sp['over_capacity_share_min']:.1f}-{100 * sp['over_capacity_share_max']:.1f}% | "
                     f"{100 * sp['trips_shared_with_draw42_min']:.1f}-{100 * sp['trips_shared_with_draw42_max']:.1f}%")
    lines.append("")
    lines.append("Per level and row, 30:00: R over draws / R over engine seeds, SUMO mean | MATSim mean | corrected ratio")
    for _, sp in spread[spread["window"] == "30:00"].iterrows():
        lines.append(f"  {sp['network']} {sp['level_k']}k {sp['row']}: SUMO {sp['alltrips_sumo_mean_draws_R']:.4f} / {sp['alltrips_sumo_mean_seeds_R']:.4f} | "
                     f"MATSim {sp['alltrips_matsim_mean_draws_R']:.4f} / {sp['alltrips_matsim_mean_seeds_R']:.4f} | "
                     f"ratio {sp['ratio_corr_draws_R']:.4f} / {sp['ratio_corr_seeds_R']:.4f}")
    lines.append("")

    # readings fixed before the runs
    c2 = spread[(spread["row"] == "C2") & (spread["window"] == "30:00")]
    wide = c2[c2["ratio_corr_draws_range"] > 0.02]
    lines.append(f"Reading 1, C2 ratio range at most 0.02 at every level: {'yes' if wide.empty else 'no'}; levels above 0.02: "
                 + (", ".join(f"{r['network']} {r['level_k']}k ({r['ratio_corr_draws_range']:.3f})" for _, r in wide.iterrows()) or "none"))
    order = []
    for d in DRAWS:
        def ratio(c, k):
            x = cell(c, k, "C2")
            return float(x[x["draw"] == d]["ratio_corr"].iloc[0])
        order.append((d, ratio("la", 50) > ratio("chicago", 50), ratio("la", 100) > ratio("chicago", 100), ratio("la", 100) > ratio("nyc", 100),
                      ratio("la", 50), ratio("chicago", 50), ratio("nyc", 50), ratio("la", 100), ratio("chicago", 100), ratio("nyc", 100)))
    holds = all(o[1] and o[2] and o[3] for o in order)
    lines.append(f"Reading 2, LA above Chicago (50k, 100k) and LA above NYC (100k) in every draw: {'yes' if holds else 'no'}")
    for o in order:
        lines.append(f"  draw {o[0]}: LA>Chicago 50k {o[1]}, LA>Chicago 100k {o[2]}, LA>NYC 100k {o[3]}; 50k LA/Chicago/NYC {o[4]:.3f}/{o[5]:.3f}/{o[6]:.3f}, "
                     f"100k {o[7]:.3f}/{o[8]:.3f}/{o[9]:.3f}")
    brk = [(c, d, float(x)) for c in ("chicago", "nyc") for d, x in zip(cell(c, 300, "B0")["draw"], cell(c, 300, "B0")["sumo_completion"])]
    lines.append(f"Reading 3, SUMO B0 completion by 30:00 below 95% at Chicago 300k and NYC 300k in every draw: {'yes' if all(x < 0.95 for _, _, x in brk) else 'no'}; "
                 + ", ".join(f"{c} draw {d} {100 * x:.1f}%" for c, d, x in brk))
    light = [(c, d, float(x)) for c in ("la", "chicago") for d, x in zip(cell(c, 10, "C2")["draw"], cell(c, 10, "C2")["fixed_set_gap_pct"])]
    lines.append(f"Reading 4, C2 gap above 2% at 10k on LA and Chicago in every draw (fixed set): {'yes' if all(x > 2 for _, _, x in light) else 'no'}; "
                 + ", ".join(f"{c} draw {d} {x:.2f}%" for c, d, x in light))
    nyc10 = cell("nyc", 10, "C2")
    lines.append("  for reference, NYC 10k C2 gap by draw: " + ", ".join(f"{d} {x:.2f}%" for d, x in zip(nyc10["draw"], nyc10["fixed_set_gap_pct"])))
    report.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()

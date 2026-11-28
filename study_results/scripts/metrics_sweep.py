"""Fixed-network sweep (T-ITS revision, E2), analysis step 3: the measures, with E1's metrics.py and ladder.py unchanged.

Runs inside the published container (numpy, pandas, SimForge's fidelity functions), with E1's scripts at /workspace/step4. Usage: python metrics_sweep.py
Reads the table sets from extract_sweep.py and writes, under ~/simforge_sweep_runs/analysis/results:
  main/, partial/, long/, levelnet/   E1's metrics.py on each table set; "original" is the 10:00 window at every level
  per_seed.csv, per_cell.csv, per_engine.csv   main/, with SUMO C3a at 10:00 from partial/ where the run was cut and nyc_500k's C3a at 30:00 from long/ (column source). Where one SUMO C3a run stands for the seeds, its R in per_engine.csv is left empty, because one run has no spread.
  ladder/   E1's ladder.py: the gap on fixed trip sets, its row-by-row decomposition, and B0's seed-to-seed noise
  spread_per_seed.csv, spread.csv   one net per network minus each level's own net, per comparison and window: SUMO's completion, SUMO's mean travel time over its own finished trips, and the corrected ratios
  panel.csv   the trips of each network's 5,000-trip level that are in every level of it, matched by origin, destination, departure, mode, source and purpose, followed through the levels
  queues_sumo.csv.gz, queues_matsim.csv.gz   vehicles on the road every 5 minutes: SUMO's summary output, MATSim's leg histogram
"""
import collections, csv, gzip, re, sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, "/workspace/step4")
from sweep_common import A, COMPARISON, CUT, END_10, END_30, FROM_E1, LEVELS, MATSIM_CONFIGS, NETWORKS, REV2, ROWS, SEEDS, SUMO_CONFIGS, demand_csv  # noqa: E402
import ladder  # noqa: E402  (E1's, unchanged)
import metrics  # noqa: E402  (E1's, unchanged)

R = A / "results"
ORDER = {s: i for i, s in enumerate(LEVELS)}
STEP_ATTR = re.compile(r'(\w+)="([^"]*)"')


def comparisons(levels, rows=None):
    return [(COMPARISON[r], s, m, levels) for r, s, m, _, _ in ROWS if rows is None or r in rows]


def run_metrics(root, out, levels, comps):
    metrics.SCENARIOS, metrics.SEEDS, metrics.COMPARISONS = levels, SEEDS, comps
    metrics.ORIGINAL_END = {s: END_10 for s in levels}
    sys.argv = ["metrics.py", str(root), str(out)]
    metrics.main()


def summary_status(name):
    with open(A / name / "summary.csv") as f:
        return {(r["config"], r["scenario"], int(r["seed"])): r for r in csv.DictReader(f)}


def merge(name, key, stands):
    """main/ with the C3a rows main/ has no result for replaced by partial/ (10:00) and long/ (30:00)."""
    main = pd.read_csv(R / "main" / name)
    part = pd.read_csv(R / "partial" / name)
    lng = pd.read_csv(R / "long" / name)
    part, lng = part[part["window"] == "original"], lng[lng["window"] == "30:00"]
    if name == "per_engine.csv":
        part, lng = part[part["config"] == "ladder_C3a_sumo"], lng[lng["config"] == "ladder_C3a_sumo"]
    swap = pd.concat([part.assign(source="partial"), lng.assign(source="long")])
    keys = set(swap[key].astype(str).apply(tuple, axis=1))
    swapped = main[key].astype(str).apply(tuple, axis=1).isin(keys)
    replaced = main[swapped]
    empty = replaced["seeds"].eq(0).all() if "seeds" in replaced else replaced["ratio"].isna().all()
    if len(replaced) != len(swap) or not empty:
        raise SystemExit(f"{name}: {len(replaced)} rows replaced for {len(swap)} new ones, all without a result: {empty}")
    out = pd.concat([main[~swapped].assign(source="main"), swap], ignore_index=True)
    if name == "per_engine.csv":
        one = out.apply(lambda r: r["config"] == "ladder_C3a_sumo" and (r["scenario"], r["window"]) in stands, axis=1)
        out.loc[one, "R"] = np.nan
        out["note"] = np.where(one, "one SUMO run stands for seeds 42-46", "")
    sort = [c for c in ("comparison", "config", "window", "seed") if c in out]
    out = out.assign(_o=out["scenario"].map(ORDER)).sort_values(["_o"] + sort, kind="stable").drop(columns="_o")
    out.to_csv(R / name, index=False)
    return len(replaced)


def spread():
    one, lv = pd.read_csv(R / "per_seed.csv"), pd.read_csv(R / "levelnet/per_seed.csv")
    key = ["comparison", "scenario", "window", "seed"]
    cols = ["sumo_completion", "alltrips_sumo_mean", "ratio_corr", "ratio_alltrips"]
    j = one[key + cols].merge(lv[key + cols], on=key, suffixes=("", "_levelnet")).dropna(subset=["ratio_corr", "ratio_corr_levelnet"])
    j["completion_pts"] = 100 * (j["sumo_completion"] - j["sumo_completion_levelnet"])
    j["sumo_mean_pct"] = 100 * (j["alltrips_sumo_mean"] / j["alltrips_sumo_mean_levelnet"] - 1)
    j["ratio_corr_change"] = j["ratio_corr"] - j["ratio_corr_levelnet"]
    j["ratio_alltrips_change"] = j["ratio_alltrips"] - j["ratio_alltrips_levelnet"]
    j.to_csv(R / "spread_per_seed.csv", index=False)
    g = j.groupby(["comparison", "scenario", "window"], sort=False)
    cell = g[["completion_pts", "sumo_mean_pct", "ratio_corr_change", "ratio_alltrips_change"]].mean()
    for c in ("completion_pts", "sumo_mean_pct", "ratio_corr_change"):
        cell[c + "_min"], cell[c + "_max"] = g[c].min(), g[c].max()
    cell["seeds"] = g.size()
    cell.reset_index().to_csv(R / "spread.csv", index=False)
    return len(j)


def panel():
    status = {d: summary_status(d) for d in ("tables", "partial", "long")}

    def table(cfg, scen, seed, wname):
        name = f"{cfg}__{scen}__s{seed}.csv.gz"
        if status["tables"].get((cfg, scen, seed), {}).get("status") == "success":
            return A / "tables/runs" / name
        d = "partial" if wname == "original" else "long"
        return A / d / "runs" / name if status[d].get((cfg, scen, seed), {}).get("status") == "success" else None

    out, sizes = [], {}
    for network, levels in NETWORKS.items():
        ids = {}
        for scen in levels:
            by_key = collections.defaultdict(list)
            with open(demand_csv(scen)) as f:
                for r in csv.DictReader(f):
                    by_key[(r["origin_node_id"], r["destination_node_id"], r["departure_time_s"], r["mode"], r["dest_source"], r["purpose"])].append(r["trip_id"])
            ids[scen] = by_key
        count = {k: min(len(ids[s].get(k, [])) for s in levels) for k in ids[levels[0]]}
        size = sizes[network] = sum(count.values())
        for scen in levels:
            chosen = {i for k, c in count.items() for i in ids[scen][k][:c]}
            st = pd.read_csv(A / "tables/static" / f"{scen}.csv.gz", dtype={"trip": str})
            mask = st["trip"].isin(chosen).to_numpy()
            if mask.sum() != size:
                raise SystemExit(f"{scen}: {mask.sum()} panel trips in the static table, expected {size}")
            sched, ff = st["sched_dep"].to_numpy(), st["ff_exact"].to_numpy()
            offset = (st["ff_matsim"] - st["ff_exact"]).to_numpy()
            cache = {}
            for wname, end in (("30:00", END_30), ("original", END_10)):
                for row, scfg, mcfg, _, _ in ROWS:
                    for seed in SEEDS:
                        ps, pm = table(scfg, scen, seed, wname), table(mcfg, scen, seed, wname)
                        if ps is None or pm is None:
                            continue
                        for p in (ps, pm):
                            if p not in cache:
                                df = pd.read_csv(p, dtype={"trip": str})
                                if not df["trip"].equals(st["trip"]):
                                    raise SystemExit(f"row order differs from the static table: {p}")
                                cache[p] = (df["status"].to_numpy(), df["tt"].to_numpy(dtype=float, na_value=np.nan))
                        (ss, ts), (sm, tm) = cache[ps], cache[pm]
                        ds, dm = (ss == 1) & (sched + ts <= end), (sm == 1) & (sched + tm <= end)
                        both = mask & ds & dm
                        mean_s, mean_m = ts[both].mean(), (tm - offset)[both].mean()
                        out.append({"network": network, "scenario": scen, "window": wname, "row": row, "seed": seed, "panel_trips": size,
                                    "sumo_finished": ds[mask].mean(), "matsim_finished": dm[mask].mean(), "both_finished": int(both.sum()),
                                    "mean_sumo": mean_s, "mean_matsim_corr": mean_m, "gap_s": mean_s - mean_m, "ratio_corr": mean_s / mean_m,
                                    "ff_exact_mean": ff[both].mean(), "mean_sumo_own": ts[mask & ds].mean(), "mean_matsim_corr_own": (tm - offset)[mask & dm].mean()})
            print(f"panel {scen} done", flush=True)
    pd.DataFrame(out).to_csv(R / "panel.csv", index=False)
    return sizes


def queues():
    keep = ["time", "loaded", "inserted", "running", "waiting", "ended", "arrived", "teleports", "halting", "meanTravelTime"]
    n_sumo = n_matsim = 0
    with gzip.open(R / "queues_sumo.csv.gz", "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scenario", "config", "seed"] + keep)
        for scen in LEVELS:
            for cfg in SUMO_CONFIGS:
                for seed in SEEDS:
                    p = A / "roots/sumo" / cfg / scen / "sumo/meso" / f"seed_{seed}" / "summary.xml"
                    if not p.exists():
                        continue
                    with open(p) as g:
                        for line in g:
                            if "<step " in line:
                                a = dict(STEP_ATTR.findall(line))
                                w.writerow([scen, cfg, seed] + [a.get(k, "") for k in keep])
                    n_sumo += 1
    with gzip.open(R / "queues_matsim.csv.gz", "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scenario", "config", "seed", "time", "departures_car", "arrivals_car", "stuck_car", "en_route_car"])
        for scen in LEVELS:
            for cfg in MATSIM_CONFIGS:
                for seed in SEEDS:
                    base = (REV2 / cfg / scen) if scen == FROM_E1 else (A / "roots/matsim" / cfg / scen)
                    p = base / "matsim/meso" / f"seed_{seed}" / "output/ITERS/it.0/0.legHistogram.txt"
                    if not p.exists():
                        continue
                    with open(p) as g:
                        head = g.readline().rstrip("\n").split("\t")
                        col = {name: i for i, name in enumerate(head)}
                        for line in g:
                            x = line.rstrip("\n").split("\t")
                            w.writerow([scen, cfg, seed, x[1], x[col["departures_car"]], x[col["arrivals_car"]], x[col["stuck_car"]], x[col["en-route_car"]]])
                    n_matsim += 1
    return n_sumo, n_matsim


def main():
    R.mkdir(parents=True, exist_ok=True)
    run_metrics(A / "tables", R / "main", LEVELS, comparisons(LEVELS))
    run_metrics(A / "partial", R / "partial", CUT + [FROM_E1], comparisons(CUT + [FROM_E1], ["C3a"]))
    run_metrics(A / "long", R / "long", [FROM_E1], comparisons([FROM_E1], ["C3a"]))
    lv_levels = sorted({r[1] for r in summary_status("levelnet")}, key=ORDER.get)
    run_metrics(A / "levelnet", R / "levelnet", lv_levels, comparisons(lv_levels))

    stands = set()
    for d in ("tables", "partial", "long"):
        for (cfg, scen, seed), r in summary_status(d).items():
            if cfg == "ladder_C3a_sumo" and "seed 42" in r.get("run_status", ""):
                stands.update((scen, w) for w in (("original",) if d == "partial" else ("30:00",) if d == "long" else ("30:00", "original")))
    for name, key in (("per_seed.csv", ["comparison", "scenario", "window", "seed"]), ("per_cell.csv", ["comparison", "scenario", "window"]), ("per_engine.csv", ["config", "scenario", "window"])):
        print(f"{name}: {merge(name, key, stands)} rows taken from partial/ and long/", flush=True)

    ladder.SCENARIOS, ladder.SENS_SCENARIOS, ladder.SEEDS = LEVELS, [], SEEDS
    ladder.ORIGINAL_END = {s: END_10 for s in LEVELS}
    ladder.ROWS, ladder.SETTINGS_ROWS, ladder.SENS_ROWS = ROWS, ["B0", "C1", "C2"], []
    sys.argv = ["ladder.py", str(A / "tables"), str(A / "partial"), str(A / "long"), str(R / "ladder")]
    try:
        ladder.main()
    except KeyError as e:
        # ladder.py's sensitivity part, which runs last, has nothing to read here: the sweep has no sensitivity rows
        if str(e) != "'gap_s'" or not all((R / "ladder" / n).exists() for n in ("ladder_per_seed.csv", "decomposition.csv", "noise.csv")):
            raise
        print("ladder: sensitivity part skipped, the sweep has no sensitivity rows", flush=True)

    print(f"spread: {spread()} seed rows", flush=True)
    print(f"panel trips per network: {panel()}", flush=True)
    n_sumo, n_matsim = queues()
    print(f"queues: SUMO runs {n_sumo}, MATSim runs {n_matsim}", flush=True)


if __name__ == "__main__":
    main()

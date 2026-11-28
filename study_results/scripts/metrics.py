"""E1 step 4, part 3 (T-ITS revision, 2026-10-22): SUMO vs MATSim metrics on the rev2 runs.

Reads the tables written by extract.py (static/, runs/, summary.csv) and writes, to <out dir>:
  per_seed.csv   one row per (comparison, scenario, window, seed)
  per_cell.csv   the same averaged over the seeds (mean, min, max where useful)
  per_engine.csv one row per (engine config, scenario, window): completion and the
                 reproducibility index R = 1 - sigma/mu of the per-seed mean travel time
Usage (repo root, local venv): python metrics.py <e1_step4 dir> <out dir>

Definitions (protocol 2026-09-28, Group A):
  travel time  from the scheduled departure in both engines: SUMO duration + departDelay,
               MATSim trav_time.
  completed    a normal arrival by the window end (scheduled departure + travel time <= end).
               SUMO trips that teleported past their arrival edge (arrival = -1) are NOT
               completed; they are counted separately.
  windows      30:00 (both engines ran to 108000 s) and each scenario's original window (the
               published SUMO end time), derived by truncating arrivals.
  matched set  trips completed by both engines in the window, same seed.
  ratio        mean SUMO travel time / mean MATSim travel time on the matched set; "corr" uses
               MATSim travel time minus its free-flow rounding offset (ff_matsim - ff_exact, the
               part 1 formula); "no-tele" drops trips that teleported at least once in SUMO.
  all-trips    the same ratio over each engine's own completed set (the paper's contrast).
  RMSE, KS     SimForge's own evaluation.metrics.fidelity functions: RMSE over the matched set,
               KS over each engine's full completed set (as in the paper).
  GEH          as in the paper: per-link counts from the shared routes of each engine's completed
               trips (MATSim the reference), share of links with GEH < 5 over every link either
               engine used (a link only one engine used counts as GEH >= 5). Vectorised; checked
               against SimForge's compute_geh_batch on the first comparison.
"""
import csv, os, sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, os.environ.get("SIMFORGE_ROOT") or str(Path(__file__).resolve().parents[4]))
from evaluation.metrics.fidelity import compute_geh_batch, compute_ks_statistic, compute_rmse  # noqa: E402

SCENARIOS = ["chicago_1k_car", "nyc_10k_car", "la_50k_car", "chicago_200k_car", "nyc_500k_car"]
SENS = ["nyc_10k_car", "nyc_500k_car"]
# E1_ONLY=chicago_1k_car,... restricts the scenarios (the small stage of the rerun).
if os.environ.get("E1_ONLY"):
    SCENARIOS = [s for s in SCENARIOS if s in os.environ["E1_ONLY"].split(",")]
    SENS = [s for s in SENS if s in SCENARIOS]
SEEDS = [42, 43, 44, 45, 46]
ORIGINAL_END = {"chicago_1k_car": 28800, "nyc_10k_car": 32400, "la_50k_car": 36000,
                "chicago_200k_car": 86400, "nyc_500k_car": 36000}
END_30 = 108000

# (comparison, SUMO config, MATSim config, scenarios). The MATSim side of C1 and A2 and the SUMO
# side of C3b and A3b were not rerun because they equal another config (rerun plan).
COMPARISONS = [
    ("B0 baseline", "ladder_B0_sumo", "ladder_B0_matsim", SCENARIOS),
    ("C1 speed variation off", "ladder_C1_sumo", "ladder_B0_matsim", SCENARIOS),
    ("C2 + same capacity", "ladder_C2_sumo", "ladder_C2_matsim", SCENARIOS),
    ("C3a + stuck rule off", "ladder_C3a_sumo", "ladder_C3a_matsim", SCENARIOS),
    ("C3b + stuck rule 300 s", "ladder_C2_sumo", "ladder_C3b_matsim", SCENARIOS),
    ("A2 same capacity alone", "ladder_A2_sumo", "ladder_C2_matsim", SCENARIOS),
    ("A3a stuck rule off alone", "ladder_A3a_sumo", "ladder_A3a_matsim", SCENARIOS),
    ("A3b stuck rule 300 s alone", "ladder_B0_sumo", "ladder_A3b_matsim", SCENARIOS),
    ("S SUMO junction control on", "sens_junction_sumo", "ladder_B0_matsim", SENS),
    ("S SUMO teleport 60 s", "sens_tele60_sumo", "ladder_B0_matsim", SENS),
    ("S SUMO teleport 900 s", "sens_tele900_sumo", "ladder_B0_matsim", SENS),
    ("S SUMO eager insertion", "sens_eager_sumo", "ladder_B0_matsim", SENS),
    ("S MATSim stuck time 60 s", "ladder_B0_sumo", "sens_stuck60_matsim", SENS),
    ("S MATSim stuck time 900 s", "ladder_B0_sumo", "sens_stuck900_matsim", SENS),
    ("S MATSim waiting not first", "ladder_B0_sumo", "sens_insertorder_matsim", SENS),
]


def main():
    root, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    status = {(r["config"], r["scenario"], int(r["seed"])): r["status"]
              for r in csv.DictReader(open(root / "summary.csv"))}
    static = {s: pd.read_csv(root / "static" / f"{s}.csv.gz", dtype={"trip": str}) for s in SCENARIOS}
    cache = {}

    # Route incidence per scenario for the GEH counts: flat link index per route entry and the
    # trip (row) it belongs to, rows in static-table order.
    incidence = {}
    for scen in SCENARIOS:
        rp = root / "routes" / f"{scen}.csv.gz"
        if not rp.exists():
            continue
        r = pd.read_csv(rp, dtype={"trip": str})
        if not r["trip"].equals(static[scen]["trip"]):
            raise SystemExit(f"route rows differ from the static table: {scen}")
        links, flat, owner = {}, [], []
        for i, edges in enumerate(r["edges"]):
            for e in edges.split():
                flat.append(links.setdefault(e, len(links)))
                owner.append(i)
        incidence[scen] = (np.array(flat, dtype=np.int64), np.array(owner, dtype=np.int64), len(links))
    geh_checked = [False]

    def geh(scen, cs, cm):
        if scen not in incidence:
            return np.nan, np.nan
        flat, owner, n = incidence[scen]
        sc = np.bincount(flat[cs[owner]], minlength=n).astype(float)
        mc = np.bincount(flat[cm[owner]], minlength=n).astype(float)
        used = (sc > 0) | (mc > 0)
        o, x = mc[used], sc[used]
        both = (o > 0) & (x > 0)
        g = np.full(o.shape, np.inf)
        g[both] = np.sqrt(2 * (x[both] - o[both]) ** 2 / (x[both] + o[both]))
        mean_g, pct = (g[both].mean() if both.any() else np.inf), 100 * (g < 5).mean()
        if not geh_checked[0]:
            ref_mean, ref_pct, _ = compute_geh_batch(o.tolist(), x.tolist())
            assert abs(ref_mean - mean_g) < 1e-9 and abs(ref_pct - pct) < 1e-9, (ref_mean, mean_g, ref_pct, pct)
            geh_checked[0] = True
        return mean_g, pct

    def load(cfg, scen, seed):
        key = (cfg, scen, seed)
        if key not in cache:
            if status.get(key) != "success":
                cache[key] = None
            else:
                df = pd.read_csv(root / "runs" / f"{cfg}__{scen}__s{seed}.csv.gz", dtype={"trip": str})
                if not df["trip"].equals(static[scen]["trip"]):
                    raise SystemExit(f"row order differs from the static table: {key}")
                cache[key] = df
        return cache[key]

    def completed(df, st, end):
        arr = st["sched_dep"].to_numpy() + df["tt"].to_numpy(dtype=float, na_value=np.nan)
        return (df["status"].to_numpy() == 1) & (arr <= end)

    # Per engine config: completion and R.
    eng_rows = []
    configs = sorted({c for _, a, b, _ in COMPARISONS for c in (a, b)})
    for cfg in configs:
        for scen in SCENARIOS:
            for wname, end in (("30:00", END_30), ("original", ORIGINAL_END[scen])):
                means, comp, past = [], [], []
                for seed in SEEDS:
                    df = load(cfg, scen, seed)
                    if df is None:
                        continue
                    st = static[scen]
                    c = completed(df, st, end)
                    comp.append(c.mean())
                    means.append(df["tt"].to_numpy(dtype=float, na_value=np.nan)[c].mean())
                    if cfg.endswith("_sumo"):
                        past.append(int((df["status"].to_numpy() == 2).sum()))
                if not means:
                    if (cfg, scen, 42) in status:
                        eng_rows.append({"config": cfg, "scenario": scen, "window": wname, "seeds": 0})
                    continue
                mu, sd = float(np.mean(means)), float(np.std(means, ddof=1)) if len(means) > 1 else 0.0
                eng_rows.append({"config": cfg, "scenario": scen, "window": wname, "seeds": len(means),
                                 "completion_mean": np.mean(comp), "completion_min": min(comp),
                                 "completion_max": max(comp), "mean_tt": mu, "R": 1 - sd / mu,
                                 "teleported_past_arrival_mean": np.mean(past) if past else ""})
    pd.DataFrame(eng_rows).to_csv(out / "per_engine.csv", index=False)
    print(f"per_engine.csv: {len(eng_rows)} rows", flush=True)

    rows = []
    for label, scfg, mcfg, scens in COMPARISONS:
        for scen in scens:
            st = static[scen]
            offset = (st["ff_matsim"] - st["ff_exact"]).to_numpy()
            for wname, end in (("30:00", END_30), ("original", ORIGINAL_END[scen])):
                for seed in SEEDS:
                    s, m = load(scfg, scen, seed), load(mcfg, scen, seed)
                    row = {"comparison": label, "sumo_config": scfg, "matsim_config": mcfg,
                           "scenario": scen, "window": wname, "seed": seed}
                    if s is None or m is None:
                        row["note"] = f"no result: SUMO {status.get((scfg, scen, seed))}, MATSim {status.get((mcfg, scen, seed))}"
                        rows.append(row)
                        continue
                    cs, cm = completed(s, st, end), completed(m, st, end)
                    ts = s["tt"].to_numpy(dtype=float, na_value=np.nan)
                    tm = m["tt"].to_numpy(dtype=float, na_value=np.nan)
                    tele = s["teleports"].to_numpy() > 0
                    both = cs & cm
                    both_nt = both & ~tele
                    rmse = compute_rmse(ts[both].tolist(), tm[both].tolist()) if both.any() else np.nan
                    ks, kscrit = compute_ks_statistic(ts[cs].tolist(), tm[cm].tolist())
                    geh_mean, geh_pct = geh(scen, cs, cm)
                    row.update({
                        "sumo_completion": cs.mean(), "matsim_completion": cm.mean(),
                        "sumo_teleported_past_arrival": int((s["status"].to_numpy() == 2).sum()),
                        "sumo_trips_teleported": int(tele.sum()),
                        "sumo_completed_teleported": int((cs & tele).sum()),
                        "matched": int(both.sum()),
                        "matched_sumo_mean": ts[both].mean(), "matched_matsim_mean": tm[both].mean(),
                        "ratio": ts[both].mean() / tm[both].mean(),
                        "ratio_corr": ts[both].mean() / (tm[both] - offset[both]).mean(),
                        "matched_no_tele": int(both_nt.sum()),
                        "ratio_no_tele": ts[both_nt].mean() / tm[both_nt].mean() if both_nt.any() else np.nan,
                        "ratio_no_tele_corr": (ts[both_nt].mean() / (tm[both_nt] - offset[both_nt]).mean()
                                               if both_nt.any() else np.nan),
                        "alltrips_sumo_mean": ts[cs].mean(), "alltrips_matsim_mean": tm[cm].mean(),
                        "ratio_alltrips": ts[cs].mean() / tm[cm].mean(),
                        "rmse": rmse, "ks": ks, "ks_crit": kscrit, "geh_mean": geh_mean, "geh_pct_lt5": geh_pct,
                        "matched_ff_exact_mean": st["ff_exact"].to_numpy()[both].mean(),
                        "matched_matsim_offset_mean": offset[both].mean(),
                    })
                    rows.append(row)
            print(f"{label} {scen} done", flush=True)
    per_seed = pd.DataFrame(rows)
    per_seed.to_csv(out / "per_seed.csv", index=False)

    agg = []
    keys = ["comparison", "sumo_config", "matsim_config", "scenario", "window"]
    for k, g in per_seed.groupby(keys, sort=False):
        r = dict(zip(keys, k))
        ok = g.dropna(subset=["ratio"]) if "ratio" in g else g.iloc[0:0]
        r["seeds"] = len(ok)
        if len(ok):
            for col in ["sumo_completion", "matsim_completion", "sumo_teleported_past_arrival",
                        "sumo_trips_teleported", "sumo_completed_teleported", "matched",
                        "matched_sumo_mean", "matched_matsim_mean", "ratio", "ratio_corr",
                        "matched_no_tele", "ratio_no_tele", "ratio_no_tele_corr", "alltrips_sumo_mean",
                        "alltrips_matsim_mean", "ratio_alltrips", "rmse", "ks", "ks_crit", "geh_mean", "geh_pct_lt5",
                        "matched_ff_exact_mean", "matched_matsim_offset_mean"]:
                r[col] = ok[col].mean()
            for col in ["ratio", "ratio_corr", "ratio_alltrips"]:
                r[col + "_min"], r[col + "_max"] = ok[col].min(), ok[col].max()
        else:
            r["note"] = g["note"].iloc[0]
        agg.append(r)
    pd.DataFrame(agg).to_csv(out / "per_cell.csv", index=False)
    print(f"per_seed.csv: {len(per_seed)} rows; per_cell.csv: {len(agg)} rows", flush=True)


if __name__ == "__main__":
    main()

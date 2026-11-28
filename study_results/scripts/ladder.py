"""E1 step 4, part 4 (T-ITS revision, 2026-11-05): the ladder on fixed sets of trips.

The matched sets in metrics.py change from row to row, so their ratios cannot be subtracted. Here every row of a set is
measured on the same trips, per scenario, window and seed. Usage (inside the published container, numpy and pandas only):
    python ladder.py <e1_step4 dir> <nyc500k_partial out dir> <long_C3a out dir> <out dir>

Trip sets:
  settings          finished in SUMO B0, C1, C2, A2 and MATSim B0, C2
  settings_no_tele  settings, without trips that teleported in any of those SUMO configs
  all               finished in every SUMO and MATSim config of the ladder that has a table for the window
Tables: nyc_500k's timed-out SUMO C3a and A3a come from nyc500k_partial at the original window, and C3a from long_C3a at
30:00 once that table exists; otherwise a config without a successful run has no row.

Gap: mean SUMO travel time minus mean MATSim travel time on the set, with MATSim corrected for its free-flow rounding as
in metrics.py (the raw gap is also written). RMSE and KS use the corrected MATSim times too. mean_depart_delay is SUMO's
waiting to enter on the set, which is part of its travel time; MATSim's table has no equivalent.

Writes to <out dir>:
  ladder_per_seed.csv   one row per (scenario, window, set, seed, ladder row)
  decomposition.csv     the same over the seeds, with the change from each row's reference: B0 for an alone step, the
                        previous step for a cumulative one. share_b0_gap_removed compares the size of the gap with B0's,
                        so a gap that crosses zero still counts by its size. change_s keeps the sign.
  interaction.csv       cumulative change from B0 against the sum of the alone changes
  noise.csv             seed-to-seed differences of SUMO B0 and MATSim B0 on the settings set
  sensitivity_per_seed.csv, sensitivity.csv
                        each Group C run against B0, on trips finished in both comparisons
"""
import csv, itertools, sys
from pathlib import Path

import numpy as np
import pandas as pd

SCENARIOS = ["chicago_1k_car", "nyc_10k_car", "la_50k_car", "chicago_200k_car", "nyc_500k_car"]
SENS_SCENARIOS = ["nyc_10k_car", "nyc_500k_car"]
SEEDS = [42, 43, 44, 45, 46]
ORIGINAL_END = {"chicago_1k_car": 28800, "nyc_10k_car": 32400, "la_50k_car": 36000, "chicago_200k_car": 86400, "nyc_500k_car": 36000}
END_30 = 108000
# (row, SUMO config, MATSim config, kind, reference row)
ROWS = [("B0", "ladder_B0_sumo", "ladder_B0_matsim", "baseline", None),
        ("C1", "ladder_C1_sumo", "ladder_B0_matsim", "cumulative", "B0"),
        ("C2", "ladder_C2_sumo", "ladder_C2_matsim", "cumulative", "C1"),
        ("C3a", "ladder_C3a_sumo", "ladder_C3a_matsim", "cumulative", "C2"),
        ("C3b", "ladder_C2_sumo", "ladder_C3b_matsim", "cumulative", "C2"),
        ("A2", "ladder_A2_sumo", "ladder_C2_matsim", "alone", "B0"),
        ("A3a", "ladder_A3a_sumo", "ladder_A3a_matsim", "alone", "B0"),
        ("A3b", "ladder_B0_sumo", "ladder_A3b_matsim", "alone", "B0")]
SETTINGS_ROWS = ["B0", "C1", "C2", "A2"]
SENS_ROWS = [("S SUMO junction control on", "sens_junction_sumo", "ladder_B0_matsim"),
             ("S SUMO teleport 60 s", "sens_tele60_sumo", "ladder_B0_matsim"),
             ("S SUMO teleport 900 s", "sens_tele900_sumo", "ladder_B0_matsim"),
             ("S SUMO eager insertion", "sens_eager_sumo", "ladder_B0_matsim"),
             ("S MATSim stuck time 60 s", "ladder_B0_sumo", "sens_stuck60_matsim"),
             ("S MATSim stuck time 900 s", "ladder_B0_sumo", "sens_stuck900_matsim"),
             ("S MATSim waiting not first", "ladder_B0_sumo", "sens_insertorder_matsim")]


def ks(a, b):
    a, b = np.sort(a), np.sort(b)
    grid = np.concatenate([a, b])
    return float(np.abs(np.searchsorted(a, grid, side="right") / len(a) - np.searchsorted(b, grid, side="right") / len(b)).max())


def measure(mask, ts, tm, offset):
    s, m = ts[mask], tm[mask]
    c = m - offset[mask]
    return {"mean_sumo": s.mean(), "mean_matsim": m.mean(), "mean_matsim_corr": c.mean(), "gap_raw_s": s.mean() - m.mean(), "gap_s": s.mean() - c.mean(),
            "ratio_raw": s.mean() / m.mean(), "ratio_corr": s.mean() / c.mean(), "rmse_raw": float(np.sqrt(np.mean((s - m) ** 2))),
            "rmse": float(np.sqrt(np.mean((s - c) ** 2))), "mae": float(np.mean(np.abs(s - c))), "ks": ks(s, c)}


def decomposition(per_seed):
    out = []
    for (scen, wname, set_name), g in per_seed.groupby(["scenario", "window", "set"], sort=False):
        by = {r: x.set_index("seed") for r, x in g.groupby("row")}
        b0 = by["B0"]
        for name, _, _, kind, ref in ROWS:
            if name not in by:
                continue
            x = by[name]
            r = {"scenario": scen, "window": wname, "set": set_name, "row": name, "kind": kind, "reference": ref or "", "seeds": len(x),
                 "trips_mean": x["trips_in_set"].mean(), "share_of_all": x["share_of_all"].mean(), "ff_mean": x["ff_exact_mean"].mean(),
                 "mean_sumo": x["mean_sumo"].mean(), "mean_matsim_corr": x["mean_matsim_corr"].mean(), "gap_raw_s": x["gap_raw_s"].mean(),
                 "gap_s": x["gap_s"].mean(), "gap_s_min": x["gap_s"].min(), "gap_s_max": x["gap_s"].max(), "ratio_corr": x["ratio_corr"].mean(),
                 "ratio_corr_min": x["ratio_corr"].min(), "ratio_corr_max": x["ratio_corr"].max(), "abs_gap_s": x["gap_s"].abs().mean(),
                 "share_b0_gap_removed": 1 - x["gap_s"].abs().mean() / b0["gap_s"].abs().mean(), "rmse": x["rmse"].mean(), "rmse_min": x["rmse"].min(),
                 "rmse_max": x["rmse"].max(), "share_b0_rmse_removed": 1 - x["rmse"].mean() / b0["rmse"].mean(), "mae": x["mae"].mean(), "ks": x["ks"].mean(),
                 "finish_sumo": x["sumo_completion"].mean(), "finish_matsim": x["matsim_completion"].mean(),
                 "finish_gap_pts": 100 * (x["sumo_completion"] - x["matsim_completion"]).mean(), "tele_share": x["tele_share"].mean(),
                 "mean_depart_delay": x["mean_depart_delay"].mean()}
            if ref:
                y = by[ref]
                change = x["gap_s"] - y["gap_s"]
                r.update({"change_s": change.mean(), "change_s_min": change.min(), "change_s_max": change.max(), "d_sumo_s": (x["mean_sumo"] - y["mean_sumo"]).mean(),
                          "d_matsim_s": (x["mean_matsim_corr"] - y["mean_matsim_corr"]).mean(), "rmse_change": (x["rmse"] - y["rmse"]).mean(),
                          "finish_gap_change_pts": 100 * ((x["sumo_completion"] - x["matsim_completion"]) - (y["sumo_completion"] - y["matsim_completion"])).mean()})
            out.append(r)
    return pd.DataFrame(out)


def interaction(per_seed):
    out = []
    parts = {"C2": ["C1", "A2"], "C3a": ["C1", "A2", "A3a"], "C3b": ["C1", "A2", "A3b"]}
    for (scen, wname, set_name), g in per_seed.groupby(["scenario", "window", "set"], sort=False):
        by = {r: x.set_index("seed")["gap_s"] for r, x in g.groupby("row")}
        for name, alone in parts.items():
            if name in by and all(a in by for a in alone):
                cumulative = by[name] - by["B0"]
                total = sum(by[a] - by["B0"] for a in alone)
                out.append({"scenario": scen, "window": wname, "set": set_name, "row": name, "alone_steps": " + ".join(alone), "cumulative_change_s": cumulative.mean(),
                            "sum_of_alone_changes_s": total.mean(), "interaction_s": (cumulative - total).mean(), "interaction_s_min": (cumulative - total).min(),
                            "interaction_s_max": (cumulative - total).max()})
    return pd.DataFrame(out)


def main():
    e1, partial, long_dir, out = (Path(a) for a in sys.argv[1:5])
    out.mkdir(parents=True, exist_ok=True)
    with open(e1 / "summary.csv") as f:
        status = {(r["config"], r["scenario"], int(r["seed"])): r["status"] for r in csv.DictReader(f)}
    configs = sorted({c for _, s, m, _, _ in ROWS for c in (s, m)} | {c for _, s, m in SENS_ROWS for c in (s, m)})
    settings_cfgs = sorted({c for name, s, m, _, _ in ROWS if name in SETTINGS_ROWS for c in (s, m)})

    def table_path(cfg, scen, seed, wname):
        name = f"{cfg}__{scen}__s{seed}.csv.gz"
        if status.get((cfg, scen, seed)) == "success":
            return e1 / "runs" / name
        extra = partial if wname == "original" else long_dir
        return extra / "runs" / name if (extra / "runs" / name).exists() else None

    seed_rows, sens_rows, noise_rows = [], [], []
    for scen in SCENARIOS:
        st = pd.read_csv(e1 / "static" / f"{scen}.csv.gz", dtype={"trip": str})
        sched, ff = st["sched_dep"].to_numpy(), st["ff_exact"].to_numpy()
        offset = (st["ff_matsim"] - st["ff_exact"]).to_numpy()
        for wname, end in (("30:00", END_30), ("original", ORIGINAL_END[scen])):
            b0_seeds = {}
            for seed in SEEDS:
                tt, done, tele, delay = {}, {}, {}, {}
                for cfg in configs:
                    p = table_path(cfg, scen, seed, wname)
                    if p is None:
                        continue
                    df = pd.read_csv(p, dtype={"trip": str})
                    if not df["trip"].equals(st["trip"]):
                        raise SystemExit(f"row order differs from the static table: {p}")
                    tt[cfg] = df["tt"].to_numpy(dtype=float, na_value=np.nan)
                    done[cfg] = (df["status"].to_numpy() == 1) & (sched + tt[cfg] <= end)
                    if cfg.endswith("_sumo"):
                        tele[cfg] = df["teleports"].to_numpy() > 0
                        delay[cfg] = df["depart_delay"].to_numpy(dtype=float, na_value=np.nan)
                settings = np.logical_and.reduce([done[c] for c in settings_cfgs])
                no_tele = settings & ~np.logical_or.reduce([tele[c] for c in settings_cfgs if c.endswith("_sumo")])
                every = np.logical_and.reduce([done[c] for _, s, m, _, _ in ROWS for c in (s, m) if c in done])
                b0_seeds[seed] = (settings, tt["ladder_B0_sumo"], tt["ladder_B0_matsim"])
                for set_name, mask, names in (("settings", settings, SETTINGS_ROWS), ("settings_no_tele", no_tele, SETTINGS_ROWS), ("all", every, [r[0] for r in ROWS])):
                    if not mask.any():
                        continue
                    for name, s, m, _, _ in ROWS:
                        if name in names and s in tt and m in tt:
                            seed_rows.append({"scenario": scen, "window": wname, "set": set_name, "seed": seed, "row": name, "sumo_config": s, "matsim_config": m,
                                              "trips_in_set": int(mask.sum()), "share_of_all": mask.mean(), "ff_exact_mean": ff[mask].mean(), "sumo_completion": done[s].mean(),
                                              "matsim_completion": done[m].mean(), "tele_share": tele[s][mask].mean(), "mean_depart_delay": delay[s][mask].mean(),
                                              **measure(mask, tt[s], tt[m], offset)})
                if scen in SENS_SCENARIOS:
                    bs, bm = "ladder_B0_sumo", "ladder_B0_matsim"
                    for label, s, m in SENS_ROWS:
                        mask = done[bs] & done[bm] & done[s] & done[m]
                        a, b = measure(mask, tt[s], tt[m], offset), measure(mask, tt[bs], tt[bm], offset)
                        sens_rows.append({"scenario": scen, "window": wname, "seed": seed, "row": label, "trips_in_set": int(mask.sum()), "share_of_all": mask.mean(),
                                          "ff_exact_mean": ff[mask].mean(), "sumo_completion": done[s].mean(), "matsim_completion": done[m].mean(), "tele_share": tele[s][mask].mean(),
                                          **a, **{f"b0_{k}": v for k, v in b.items()}, "b0_sumo_completion": done[bs].mean(), "b0_matsim_completion": done[bm].mean()})
            for a, b in itertools.combinations(SEEDS, 2):
                mask = b0_seeds[a][0] & b0_seeds[b][0]
                for engine, idx in (("sumo", 1), ("matsim", 2)):
                    d = b0_seeds[a][idx][mask] - b0_seeds[b][idx][mask]
                    noise_rows.append({"scenario": scen, "window": wname, "engine": engine, "seed_a": a, "seed_b": b, "trips": int(mask.sum()),
                                       "rmse": float(np.sqrt(np.mean(d ** 2))), "mean_diff_abs": float(abs(d.mean()))})
            print(f"{scen} {wname} done", flush=True)

    per_seed = pd.DataFrame(seed_rows)
    per_seed.to_csv(out / "ladder_per_seed.csv", index=False)
    dec = decomposition(per_seed)
    dec.to_csv(out / "decomposition.csv", index=False)
    interaction(per_seed).to_csv(out / "interaction.csv", index=False)
    pd.DataFrame(noise_rows).groupby(["scenario", "window", "engine"], sort=False).agg(pairs=("rmse", "size"), trips_mean=("trips", "mean"), rmse_mean=("rmse", "mean"), rmse_min=("rmse", "min"), rmse_max=("rmse", "max"),
                                                                                         mean_diff_abs_mean=("mean_diff_abs", "mean"), mean_diff_abs_max=("mean_diff_abs", "max")).reset_index().to_csv(out / "noise.csv", index=False)
    sens = pd.DataFrame(sens_rows)
    sens.to_csv(out / "sensitivity_per_seed.csv", index=False)
    sens = sens.assign(change_s=sens["gap_s"] - sens["b0_gap_s"], rmse_change=sens["rmse"] - sens["b0_rmse"])
    keep = ["trips_in_set", "share_of_all", "ff_exact_mean", "sumo_completion", "matsim_completion", "tele_share", "mean_sumo", "mean_matsim_corr", "gap_s", "ratio_corr", "rmse", "ks",
            "b0_mean_sumo", "b0_mean_matsim_corr", "b0_gap_s", "b0_ratio_corr", "b0_rmse", "b0_ks", "b0_sumo_completion", "b0_matsim_completion", "change_s", "rmse_change"]
    cell = sens.groupby(["scenario", "window", "row"], sort=False)[keep].mean()
    cell["change_s_min"] = sens.groupby(["scenario", "window", "row"], sort=False)["change_s"].min()
    cell["change_s_max"] = sens.groupby(["scenario", "window", "row"], sort=False)["change_s"].max()
    cell.reset_index().to_csv(out / "sensitivity.csv", index=False)
    print(f"ladder_per_seed.csv: {len(per_seed)} rows; decomposition.csv: {len(dec)} rows; sensitivity_per_seed.csv: {len(sens)} rows", flush=True)


if __name__ == "__main__":
    main()

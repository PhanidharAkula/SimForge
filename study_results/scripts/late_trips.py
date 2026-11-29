"""E1 step 4 (T-ITS revision, 2026-11-06): the late trips behind the nyc_500k ratio on the all set at 30:00.

For each seed: the B0 corrected ratio on the all set at 30:00 and at 10:00, and the B0 means of the trips in the 30:00 set but not
the 10:00 set. Done with and without SUMO C3a in the 30:00 set; the version without it must reproduce the figures reported before
the long run existed (1.30, 9,006 trips, 9,085 s and 1,790 s). Also each engine's last arrival at C3a. Usage (inside the published
container, numpy and pandas only): python late_trips.py <e1_step4 dir> <nyc500k_partial out dir> <long_C3a out dir>
"""
import csv, sys
from pathlib import Path

import numpy as np
import pandas as pd

SCEN = "nyc_500k_car"
SEEDS = [42, 43, 44, 45, 46]
CONFIGS = ["ladder_B0_sumo", "ladder_C1_sumo", "ladder_C2_sumo", "ladder_C3a_sumo", "ladder_A2_sumo", "ladder_A3a_sumo",
           "ladder_B0_matsim", "ladder_C2_matsim", "ladder_C3a_matsim", "ladder_C3b_matsim", "ladder_A3a_matsim", "ladder_A3b_matsim"]
e1, partial, long_dir = (Path(a) for a in sys.argv[1:4])
with open(e1 / "summary.csv") as f:
    status = {(r["config"], r["scenario"], int(r["seed"])): r["status"] for r in csv.DictReader(f)}
st = pd.read_csv(e1 / "static" / f"{SCEN}.csv.gz", dtype={"trip": str})
sched = st["sched_dep"].to_numpy()
offset = (st["ff_matsim"] - st["ff_exact"]).to_numpy()
ff = st["ff_exact"].to_numpy()


def table(cfg, seed, window):
    name = f"{cfg}__{SCEN}__s{seed}.csv.gz"
    if status.get((cfg, SCEN, seed)) == "success":
        p = e1 / "runs" / name
    else:
        p = (partial if window == "original" else long_dir) / "runs" / name
        if not p.exists():
            return None
    df = pd.read_csv(p, dtype={"trip": str})
    assert df["trip"].equals(st["trip"]), p
    return df


rows = []
for seed in SEEDS:
    tt30, done30, done10 = {}, {}, {}
    for cfg in CONFIGS:
        df = table(cfg, seed, "30:00")
        if df is not None:
            tt30[cfg] = df["tt"].to_numpy(dtype=float, na_value=np.nan)
            done30[cfg] = (df["status"].to_numpy() == 1) & (sched + tt30[cfg] <= 108000)
        df = table(cfg, seed, "original")
        t = df["tt"].to_numpy(dtype=float, na_value=np.nan)
        done10[cfg] = (df["status"].to_numpy() == 1) & (sched + t <= 36000)
    set10 = np.logical_and.reduce(list(done10.values()))
    with_c3a = np.logical_and.reduce(list(done30.values()))
    without = np.logical_and.reduce([v for k, v in done30.items() if k != "ladder_C3a_sumo"])
    s, m = tt30["ladder_B0_sumo"], tt30["ladder_B0_matsim"]
    c = m - offset
    for label, set30 in (("without SUMO C3a", without), ("with SUMO C3a", with_c3a)):
        extra = set30 & ~set10
        rows.append({"set": label, "seed": seed, "trips30": int(set30.sum()), "share30": set30.mean(), "ff30": ff[set30].mean(), "trips10": int(set10.sum()), "ff10": ff[set10].mean(),
                     "b0_ratio30": s[set30].mean() / c[set30].mean(), "b0_ratio10": s[set10].mean() / c[set10].mean(), "extra": int(extra.sum()),
                     "extra_sumo": s[extra].mean(), "extra_matsim": m[extra].mean(), "extra_matsim_corr": c[extra].mean(), "in10_not30": int((set10 & ~set30).sum())})
    rows[-1]["matsim_c3a_last_arrival"] = float(np.nanmax((sched + tt30["ladder_C3a_matsim"])[done30["ladder_C3a_matsim"]]))
    rows[-1]["sumo_c3a_last_arrival"] = float(np.nanmax((sched + tt30["ladder_C3a_sumo"])[done30["ladder_C3a_sumo"]]))
out = pd.DataFrame(rows)
pd.set_option("display.width", 250, "display.max_columns", 60)
print(out.to_string())
print(out.groupby("set", sort=False).mean(numeric_only=True).T.to_string())

"""E1 step 4, part 4 (T-ITS revision, 2026-11-05): independent re-computation of ladder.py cells.

Plain csv + math only (no pandas, no numpy): sets are built from trip ids rather than masks, and KS by walking two sorted
lists. Usage: python3 crosscheck_ladder.py <e1_step4 dir> <nyc500k_partial out dir> <long_C3a out dir> <ladder out dir>
"""
import csv, gzip, math, sys
from pathlib import Path

e1, partial, long_dir, out = (Path(a) for a in sys.argv[1:5])
ORIG = {"chicago_1k_car": 28800, "nyc_10k_car": 32400, "la_50k_car": 36000, "chicago_200k_car": 86400, "nyc_500k_car": 36000}
ROWS = {"B0": ("ladder_B0_sumo", "ladder_B0_matsim"), "C1": ("ladder_C1_sumo", "ladder_B0_matsim"), "C2": ("ladder_C2_sumo", "ladder_C2_matsim"),
        "C3a": ("ladder_C3a_sumo", "ladder_C3a_matsim"), "C3b": ("ladder_C2_sumo", "ladder_C3b_matsim"), "A2": ("ladder_A2_sumo", "ladder_C2_matsim"),
        "A3a": ("ladder_A3a_sumo", "ladder_A3a_matsim"), "A3b": ("ladder_B0_sumo", "ladder_A3b_matsim")}
SETTINGS = ["B0", "C1", "C2", "A2"]
CELLS = [("la_50k_car", "30:00", "settings", 43, "C2"), ("nyc_10k_car", "30:00", "settings_no_tele", 46, "A2"), ("chicago_200k_car", "30:00", "settings", 45, "C1"),
         ("chicago_200k_car", "30:00", "all", 45, "C3a"), ("chicago_200k_car", "original", "all", 42, "A3b"), ("nyc_500k_car", "30:00", "settings", 42, "B0"),
         ("nyc_500k_car", "original", "all", 44, "A3a"), ("nyc_500k_car", "30:00", "all", 45, "C3a")]
SENS = [("nyc_500k_car", "30:00", 43, "S SUMO teleport 900 s", "sens_tele900_sumo", "ladder_B0_matsim"), ("nyc_10k_car", "original", 45, "S MATSim stuck time 60 s", "ladder_B0_sumo", "sens_stuck60_matsim")]

with open(e1 / "summary.csv") as f:
    status = {(r["config"], r["scenario"], int(r["seed"])): r["status"] for r in csv.DictReader(f)}


def read_table(cfg, scen, seed, window):
    name = f"{cfg}__{scen}__s{seed}.csv.gz"
    if status.get((cfg, scen, seed)) == "success":
        p = e1 / "runs" / name
    else:
        p = (partial if window == "original" else long_dir) / "runs" / name
        if not p.exists():
            return None
    with gzip.open(p, "rt") as f:
        return {r["trip"]: (r["status"], r["tt"], r.get("teleports", "0")) for r in csv.DictReader(f)}


def static(scen):
    with gzip.open(e1 / "static" / f"{scen}.csv.gz", "rt") as f:
        return {r["trip"]: (int(r["sched_dep"]), float(r["ff_matsim"]) - float(r["ff_exact"]), float(r["ff_exact"])) for r in csv.DictReader(f)}


def finished(table, st, end):
    return {t for t, r in table.items() if r[0] == "1" and st[t][0] + float(r[1]) <= end}


def walk_ks(a, b):
    a, b = sorted(a), sorted(b)
    i, j, best = 0, 0, 0.0
    while i < len(a) or j < len(b):
        v = min(a[i] if i < len(a) else math.inf, b[j] if j < len(b) else math.inf)
        while i < len(a) and a[i] == v:
            i += 1
        while j < len(b) and b[j] == v:
            j += 1
        best = max(best, abs(i / len(a) - j / len(b)))
    return best


def measures(trips, s, m, st):
    ts = [float(s[t][1]) for t in trips]
    tc = [float(m[t][1]) - st[t][1] for t in trips]
    n = len(trips)
    return {"trips_in_set": n, "mean_sumo": sum(ts) / n, "mean_matsim_corr": sum(tc) / n, "gap_s": (sum(ts) - sum(tc)) / n, "ratio_corr": sum(ts) / sum(tc),
            "rmse": math.sqrt(sum((a - b) ** 2 for a, b in zip(ts, tc)) / n), "mae": sum(abs(a - b) for a, b in zip(ts, tc)) / n, "ks": walk_ks(ts, tc),
            "ff_exact_mean": sum(st[t][2] for t in trips) / n}


with open(out / "ladder_per_seed.csv") as f:
    ladder = list(csv.DictReader(f))
with open(out / "sensitivity_per_seed.csv") as f:
    sensitivity = list(csv.DictReader(f))

for scen, window, set_name, seed, row in CELLS:
    st = static(scen)
    end = 108000 if window == "30:00" else ORIG[scen]
    names = SETTINGS if set_name != "all" else list(ROWS)
    cfgs = sorted({c for n in names for c in ROWS[n]})
    tabs = {c: read_table(c, scen, seed, window) for c in cfgs}
    tabs = {c: t for c, t in tabs.items() if t is not None}
    trips = set.intersection(*(finished(t, st, end) for t in tabs.values()))
    if set_name == "settings_no_tele":
        trips = {t for t in trips if all(int(tabs[c][t][2]) == 0 for c in cfgs if c.endswith("_sumo"))}
    s, m = ROWS[row]
    mine = measures(trips, tabs[s], tabs[m], st)
    ref = next(r for r in ladder if r["scenario"] == scen and r["window"] == window and r["set"] == set_name and r["seed"] == str(seed) and r["row"] == row)
    worst = max(abs(v - float(ref[k])) / max(1e-12, abs(v)) for k, v in mine.items())
    print(f"{scen} {window} {set_name} s{seed} {row}: trips {mine['trips_in_set']}, gap {mine['gap_s']:.3f} s, ratio {mine['ratio_corr']:.5f}, rmse {mine['rmse']:.2f}, ks {mine['ks']:.4f} | max relative difference {worst:.2e}")

for scen, window, seed, label, s, m in SENS:
    st = static(scen)
    end = 108000 if window == "30:00" else ORIG[scen]
    bs, bm = ROWS["B0"]
    tabs = {c: read_table(c, scen, seed, window) for c in {bs, bm, s, m}}
    trips = set.intersection(*(finished(t, st, end) for t in tabs.values()))
    mine, base = measures(trips, tabs[s], tabs[m], st), measures(trips, tabs[bs], tabs[bm], st)
    ref = next(r for r in sensitivity if r["scenario"] == scen and r["window"] == window and r["seed"] == str(seed) and r["row"] == label)
    pairs = [(mine[k], ref[k]) for k in ("trips_in_set", "gap_s", "ratio_corr", "rmse")] + [(base[k], ref["b0_" + k]) for k in ("gap_s", "ratio_corr", "rmse")]
    worst = max(abs(a - float(b)) / max(1e-12, abs(a)) for a, b in pairs)
    print(f"{scen} {window} s{seed} {label}: trips {mine['trips_in_set']}, gap {mine['gap_s']:.3f} s vs B0 {base['gap_s']:.3f} s | max relative difference {worst:.2e}")

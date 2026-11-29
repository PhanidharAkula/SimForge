"""Fixed-network sweep (T-ITS revision, E2), analysis step 4: independent re-computation of cells metrics_sweep.py wrote, and nyc_500k's rows against E1's.

Plain csv, gzip and math only (no pandas, numpy or E1 code): trip sets are built from trip ids in the per-trip tables. Usage: python3 crosscheck_sweep.py
"""
import csv, gzip, math, sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_common import A, COMPARISON, E1_LONG, E1_PARTIAL, E1_TABLES, END_10, END_30, FROM_E1, NETWORKS, demand_csv  # noqa: E402

R = A / "results"
WIN = {"30:00": END_30, "original": END_10}
PAIRS = {"B0": ("ladder_B0_sumo", "ladder_B0_matsim"), "C1": ("ladder_C1_sumo", "ladder_B0_matsim"), "C2": ("ladder_C2_sumo", "ladder_C2_matsim"),
         "C3a": ("ladder_C3a_sumo", "ladder_C3a_matsim"), "C3b": ("ladder_C2_sumo", "ladder_C3b_matsim")}
SETTINGS = ["ladder_B0_sumo", "ladder_C1_sumo", "ladder_C2_sumo", "ladder_B0_matsim", "ladder_C2_matsim"]
EVERY = SETTINGS + ["ladder_C3a_sumo", "ladder_C3a_matsim", "ladder_C3b_matsim"]
METRIC_CELLS = [("B0", "sweep_nyc_r20_005k_car", 42, "30:00"), ("C1", "sweep_chicago_r15_050k_car", 43, "original"), ("C2", "sweep_la_r10_025k_car", 44, "30:00"),
                ("C3a", "sweep_nyc_r20_100k_car", 45, "30:00"), ("C3b", "sweep_chicago_r15_200k_car", 46, "original"), ("C3a", "sweep_nyc_r20_400k_car", 43, "original"),
                ("C3a", "nyc_500k_car", 44, "30:00"), ("C2", "la_50k_car", 42, "30:00"), ("B0", "sweep_la_r10_100k_car", 46, "original"), ("C3a", "sweep_chicago_r15_300k_car", 42, "original")]
LADDER_CELLS = [("sweep_nyc_r20_050k_car", "30:00", "settings", 43, "C2"), ("sweep_chicago_r15_300k_car", "original", "all", 45, "C3a"), ("la_50k_car", "30:00", "all", 42, "C3b"),
                ("sweep_la_r10_010k_car", "original", "settings", 44, "C1")]
SPREAD_CELLS = [("C2", "sweep_nyc_r20_100k_car", 42, "30:00"), ("B0", "la_50k_car", 42, "30:00"), ("C3a", "sweep_chicago_r15_050k_car", 42, "original")]
PANEL_CELLS = [("nyc", "sweep_nyc_r20_200k_car", "B0", 42, "30:00"), ("la", "la_50k_car", "C3a", 44, "original")]
worst = [0.0]


def read(p):
    with gzip.open(p, "rt") as f:
        return {r["trip"]: r for r in csv.DictReader(f)}


def summary(kind):
    with open(A / kind / "summary.csv") as f:
        return {(r["config"], r["scenario"], int(r["seed"])): r["status"] for r in csv.DictReader(f)}


STATUS = {k: summary(k) for k in ("tables", "partial", "long", "levelnet")}


def path(cfg, scen, seed, win, kind="tables"):
    name = f"{cfg}__{scen}__s{seed}.csv.gz"
    if STATUS[kind].get((cfg, scen, seed)) == "success":
        return A / kind / "runs" / name
    other = "partial" if win == "original" else "long"
    if kind == "tables" and STATUS[other].get((cfg, scen, seed)) == "success":
        return A / other / "runs" / name
    return None


def done(rows, st, end):
    return {t for t, r in rows.items() if r["status"] == "1" and int(st[t]["sched_dep"]) + float(r["tt"]) <= end}


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs)


def compare(label, mine, ref):
    rel = max(abs(v - float(ref[k])) / max(1e-12, abs(v)) for k, v in mine.items())
    worst[0] = max(worst[0], rel)
    print(f"{label}: " + ", ".join(f"{k} {v:.6g}" for k, v in mine.items()) + f" | max relative difference {rel:.2e}", flush=True)


def metric_cell(row, scen, seed, win, kind="tables"):
    scfg, mcfg = PAIRS[row]
    st = read(A / "tables/static" / f"{scen}.csv.gz")
    s, m = read(path(scfg, scen, seed, win, kind)), read(path(mcfg, scen, seed, win, kind))
    end = WIN[win]
    cs, cm = done(s, st, end), done(m, st, end)
    both = cs & cm
    off = {t: float(st[t]["ff_matsim"]) - float(st[t]["ff_exact"]) for t in both}
    ms, mm = mean(float(s[t]["tt"]) for t in both), mean(float(m[t]["tt"]) for t in both)
    mc = mean(float(m[t]["tt"]) - off[t] for t in both)
    return {"sumo_completion": len(cs) / len(st), "matsim_completion": len(cm) / len(st), "matched": len(both), "ratio": ms / mm, "ratio_corr": ms / mc,
            "ratio_alltrips": mean(float(s[t]["tt"]) for t in cs) / mean(float(m[t]["tt"]) for t in cm),
            "rmse": math.sqrt(mean((float(s[t]["tt"]) - float(m[t]["tt"])) ** 2 for t in both))}


def find(rows, **kv):
    hits = [r for r in rows if all(r[k] == str(v) for k, v in kv.items())]
    if len(hits) != 1:
        raise SystemExit(f"{len(hits)} rows for {kv}")
    return hits[0]


def load(p):
    with open(p) as f:
        return list(csv.DictReader(f))


per_seed, ladder_rows, spread_rows, panel_rows = load(R / "per_seed.csv"), load(R / "ladder/ladder_per_seed.csv"), load(R / "spread_per_seed.csv"), load(R / "panel.csv")
levelnet_rows = load(R / "levelnet/per_seed.csv")

print("== metrics, merged per_seed.csv")
for row, scen, seed, win in METRIC_CELLS:
    compare(f"{row} {scen} s{seed} {win}", metric_cell(row, scen, seed, win), find(per_seed, comparison=COMPARISON[row], scenario=scen, seed=seed, window=win))

print("== ladder on fixed trip sets")
for scen, win, set_name, seed, row in LADDER_CELLS:
    st = read(A / "tables/static" / f"{scen}.csv.gz")
    tables = {c: read(p) for c in EVERY if (p := path(c, scen, seed, win)) is not None}
    fin = {c: done(t, st, WIN[win]) for c, t in tables.items()}
    trips = set.intersection(*[fin[c] for c in (SETTINGS if set_name == "settings" else tables)])
    s, m = tables[PAIRS[row][0]], tables[PAIRS[row][1]]
    off = {t: float(st[t]["ff_matsim"]) - float(st[t]["ff_exact"]) for t in trips}
    ms, mc = mean(float(s[t]["tt"]) for t in trips), mean(float(m[t]["tt"]) - off[t] for t in trips)
    mine = {"trips_in_set": len(trips), "gap_s": ms - mc, "ratio_corr": ms / mc, "rmse": math.sqrt(mean((float(s[t]["tt"]) - float(m[t]["tt"]) + off[t]) ** 2 for t in trips))}
    compare(f"{row} {scen} s{seed} {win} {set_name}", mine, find(ladder_rows, scenario=scen, window=win, set=set_name, seed=seed, row=row))

print("== one net against each level's own net")
for row, scen, seed, win in SPREAD_CELLS:
    a, b = metric_cell(row, scen, seed, win), metric_cell(row, scen, seed, win, "levelnet")
    compare(f"{row} {scen} s{seed} {win} level net", {k: b[k] for k in ("ratio_corr", "sumo_completion")}, find(levelnet_rows, comparison=COMPARISON[row], scenario=scen, seed=seed, window=win))
    compare(f"{row} {scen} s{seed} {win} change", {"ratio_corr_change": a["ratio_corr"] - b["ratio_corr"]}, find(spread_rows, comparison=COMPARISON[row], scenario=scen, seed=seed, window=win))

print("== panel of the 5,000-trip level")
for network, scen, row, seed, win in PANEL_CELLS:
    levels = NETWORKS[network]
    ids = {}
    for lv in levels:
        by_key = defaultdict(list)
        with open(demand_csv(lv)) as f:
            for r in csv.DictReader(f):
                by_key[(r["origin_node_id"], r["destination_node_id"], r["departure_time_s"], r["mode"], r["dest_source"], r["purpose"])].append(r["trip_id"])
        ids[lv] = by_key
    counts = [Counter({k: len(v) for k, v in ids[lv].items()}) for lv in levels]
    common = counts[0]
    for c in counts[1:]:
        common &= c
    trips = {i for k, c in common.items() for i in ids[scen][k][:c]}
    st = read(A / "tables/static" / f"{scen}.csv.gz")
    s, m = read(path(PAIRS[row][0], scen, seed, win)), read(path(PAIRS[row][1], scen, seed, win))
    both = trips & done(s, st, WIN[win]) & done(m, st, WIN[win])
    ms = mean(float(s[t]["tt"]) for t in both)
    mc = mean(float(m[t]["tt"]) - (float(st[t]["ff_matsim"]) - float(st[t]["ff_exact"])) for t in both)
    compare(f"panel {network} {scen} {row} s{seed} {win}", {"panel_trips": len(trips), "both_finished": len(both), "ratio_corr": ms / mc},
            find(panel_rows, network=network, scenario=scen, row=row, seed=seed, window=win))

print("== nyc_500k against E1's results (same runs and tables)")
e1 = {"main": load(E1_TABLES / "results/per_seed.csv"), "partial": load(E1_PARTIAL / "results/per_seed.csv"), "long": load(E1_LONG / "results/per_seed.csv")}
mine_rows = [r for r in per_seed if r["scenario"] == FROM_E1]
checked, rel_max = 0, 0.0
for r in mine_rows:
    if r["ratio"] == "":
        continue
    ref = [x for x in e1[r["source"]] if x["comparison"] == r["comparison"] and x["scenario"] == FROM_E1 and x["window"] == r["window"] and x["seed"] == r["seed"]]
    if len(ref) != 1:
        raise SystemExit(f"E1 rows for {r['comparison']} {r['window']} s{r['seed']}: {len(ref)}")
    for k, v in r.items():
        if k in ("comparison", "sumo_config", "matsim_config", "scenario", "window", "seed", "note", "source") or v == "":
            continue
        rel = abs(float(v) - float(ref[0][k])) / max(1e-12, abs(float(v)))
        rel_max = max(rel_max, rel)
    checked += 1
worst[0] = max(worst[0], rel_max)
print(f"nyc_500k rows compared with E1's: {checked} of {len(mine_rows)} (the rest have no result in either), max relative difference {rel_max:.2e}")
print(f"largest relative difference in all checks: {worst[0]:.2e}")

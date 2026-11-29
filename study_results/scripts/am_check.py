"""Fixed-network sweep (T-ITS revision, E2), the reading on chicago_200k: do its morning trips behave like the sweep's Chicago 100k, which holds exactly those trips without the evening half?

Plain Python on the host. E1's chicago_200k per-trip tables (on its own net) against the sweep's Chicago 100k tables (on Chicago's net). First confirms that the two trip sets are the same, matched by origin, destination, departure, mode, source and purpose. Then, per row, window and seed: the share of the trips finished in each engine, and the corrected SUMO/MATSim ratio on the trips both finished, for chicago_200k's morning trips (purpose with _AM: work, school and chained work legs) and for all of Chicago 100k's.
Usage: python3 am_check.py
"""
import csv, gzip, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_common import A, E1_BUNDLES, E1_TABLES, END_10, END_30, SEEDS, SWEEP_BUNDLES  # noqa: E402

PAIRS = {"B0": ("ladder_B0_sumo", "ladder_B0_matsim"), "C1": ("ladder_C1_sumo", "ladder_B0_matsim"), "C2": ("ladder_C2_sumo", "ladder_C2_matsim"),
         "C3b": ("ladder_C2_sumo", "ladder_C3b_matsim"), "C3a": ("ladder_C3a_sumo", "ladder_C3a_matsim")}
TIER, LEVEL = "chicago_200k_car", "sweep_chicago_r15_100k_car"


def demand(path):
    with open(path) as f:
        return {r["trip_id"]: (r["origin_node_id"], r["destination_node_id"], r["departure_time_s"], r["mode"], r["dest_source"], r["purpose"]) for r in csv.DictReader(f)}


def read(path):
    with gzip.open(path, "rt") as f:
        return {r["trip"]: r for r in csv.DictReader(f)}


tier, level = demand(E1_BUNDLES / TIER / "demand.csv"), demand(SWEEP_BUNDLES / LEVEL / "demand.csv")
purposes = Counter(k[5] for k in tier.values())
am = {t for t, k in tier.items() if "_AM" in k[5]}
print(f"chicago_200k purposes: {dict(sorted(purposes.items()))}")
print(f"morning trips {len(am)}; Chicago 100k trips {len(level)}; same trips by key: {Counter(tier[t] for t in am) == Counter(level.values())}")

sets = {TIER: (E1_TABLES, am), LEVEL: (A / "tables", set(level))}
print("row  window  set            seeds  SUMO finished  MATSim finished  ratio mean (min-max)")
for row, (scfg, mcfg) in PAIRS.items():
    for wname, end in (("30:00", END_30), ("10:00", END_10)):
        for scen, (root, trips) in sets.items():
            st = read(root / "static" / f"{scen}.csv.gz")
            ratios, fs, fm = [], [], []
            for seed in SEEDS:
                s, m = read(root / "runs" / f"{scfg}__{scen}__s{seed}.csv.gz"), read(root / "runs" / f"{mcfg}__{scen}__s{seed}.csv.gz")
                ds = {t for t in trips if s[t]["status"] == "1" and int(st[t]["sched_dep"]) + float(s[t]["tt"]) <= end}
                dm = {t for t in trips if m[t]["status"] == "1" and int(st[t]["sched_dep"]) + float(m[t]["tt"]) <= end}
                both = ds & dm
                ms = sum(float(s[t]["tt"]) for t in both) / len(both)
                mc = sum(float(m[t]["tt"]) - (float(st[t]["ff_matsim"]) - float(st[t]["ff_exact"])) for t in both) / len(both)
                ratios.append(ms / mc)
                fs.append(len(ds) / len(trips))
                fm.append(len(dm) / len(trips))
            name = "200k morning" if scen == TIER else "100k all"
            print(f"{row:4} {wname:7} {name:14} {len(ratios):5}  {100 * sum(fs) / len(fs):12.1f}%  {100 * sum(fm) / len(fm):14.1f}%  {sum(ratios) / len(ratios):.3f} ({min(ratios):.3f}-{max(ratios):.3f})", flush=True)

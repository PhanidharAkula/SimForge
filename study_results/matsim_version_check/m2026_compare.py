"""MATSim 2026.0 against MATSim 15.0 on identical inputs (T-ITS revision, version check).

For each run: the seed-42 MATSim 15.0 run of the published ladder (its config.xml, network.xml, plans.xml and
vehicles.xml, copied unchanged) is rerun with MATSim 2026.0 under Java 25. Compared per trip: trav_time from
output_trips (2026.0 writes .csv.zst, 15.0 .csv.gz). Then the SUMO/MATSim corrected ratio is computed the
paper's way, with each MATSim version: trips completed by 30:00 in both engines, MATSim time minus its free-flow
rounding offset (ff_matsim - ff_exact from the E1 static table), SUMO time from the E1 per-trip table.

Usage: python3 m2026_compare.py  (paths are the cluster's)
"""
import csv, gzip, io, subprocess, sys
from pathlib import Path

HOME = Path.home()
V15 = HOME / "simforge_rev2_runs/runs"
V26 = HOME / "matsim2026/runs"
E1 = HOME / "simforge_rev3_runs/e1_step4"
END = 108000
RUNS = [("chicago_1k_car", "chicago_1k", "B0"), ("chicago_1k_car", "chicago_1k", "C2"),
        ("la_50k_car", "la_50k", "B0"), ("la_50k_car", "la_50k", "C2")]


def hms(x):
    h, m, s = x.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def trips(path):
    if path.suffix == ".zst":
        text = subprocess.run(["zstdcat", str(path)], capture_output=True, text=True, check=True).stdout
        f = io.StringIO(text)
    else:
        f = gzip.open(path, "rt")
    out = {}
    for row in csv.DictReader(f, delimiter=";"):
        out[row["person"][len("person_"):]] = (hms(row["dep_time"]), hms(row["trav_time"]))
    return out


def table(path, cols):
    with gzip.open(path, "rt") as f:
        return {r["trip"]: r for r in csv.DictReader(f)}


def main():
    for scen, short, row in RUNS:
        p15 = V15 / f"ladder_{row}_matsim/{scen}/matsim/meso/seed_42/output/output_trips.csv.gz"
        p26 = V26 / f"{short}_{row}_s42/output/output_trips.csv.zst"
        if not p26.exists():
            print(f"{short} {row}: no MATSim 2026.0 output yet"); continue
        a, b = trips(p15), trips(p26)
        common = [t for t in a if t in b]
        same = sum(1 for t in common if a[t][1] == b[t][1])
        diffs = [b[t][1] - a[t][1] for t in common]
        dep_same = sum(1 for t in common if a[t][0] == b[t][0])
        static = table(E1 / f"static/{scen}.csv.gz", None)
        sumo = table(E1 / f"runs/ladder_{row}_sumo__{scen}__s42.csv.gz", None)
        line = (f"{short} {row}: trips 15.0 {len(a)}, 2026.0 {len(b)}, in both {len(common)}; same departure {dep_same}; "
                f"identical travel time {same} ({100 * same / max(1, len(common)):.2f}%); "
                f"mean 15.0 {sum(a[t][1] for t in common) / len(common):.2f} s, 2026.0 {sum(b[t][1] for t in common) / len(common):.2f} s; "
                f"mean |diff| {sum(abs(d) for d in diffs) / len(diffs):.3f} s, max |diff| {max(abs(d) for d in diffs):.1f} s")
        print(line)
        for name, m in (("15.0", a), ("2026.0", b)):
            ss = mm = 0.0; n = 0
            for t, r in sumo.items():
                if r["status"] != "1" or t not in m: continue
                sched = float(static[t]["sched_dep"]); stt = float(r["tt"]); mtt = m[t][1]
                if sched + stt > END or sched + mtt > END: continue
                off = float(static[t]["ff_matsim"]) - float(static[t]["ff_exact"])
                ss += stt; mm += mtt - off; n += 1
            print(f"    corrected SUMO/MATSim ratio with MATSim {name}: {ss / mm:.4f} on {n} trips")


if __name__ == "__main__":
    main()

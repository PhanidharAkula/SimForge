"""Measured discharge per lane on the corridors, against each engine's nominal capacity.

For every run written by run.sbatch: arrivals at the end of the corridor between 3,600 and 7,200 s, per lane, so
veh/h per lane. SUMO arrival times come from tripinfo.xml (arrival attribute, normal arrivals only); MATSim's from
output_trips.csv.gz (dep_time + trav_time). Nominal rates: SUMO meso's headway formula per lane,
3600 / (tau + 7.5 / v), with tau 1.13 s (free to free, B0) or 1.73 s (C2), and the jam-to-free rate at 1.73 s for
B0; MATSim's link capacity per lane, 1,800 veh/h at B0 and 3600 / (1.73 + 7.5 / v) at C2. Also counts SUMO's
teleports and MATSim's stuck agents in each run.

Usage: python analyze.py <work dir>   (the folder run.sbatch used, holding runs/)
"""
import csv
import gzip
import re
import sys
from pathlib import Path

SPEEDS = (8.33, 13.89, 22.22)
LANES = (1, 2, 3)
T0, T1 = 3600.0, 7200.0


def hms(x):
    h, m, s = x.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def sumo_arrivals(d: Path):
    text = (d / "tripinfo.xml").read_text()
    arr = [float(a) for a in re.findall(r'<tripinfo [^>]*?arrival="([-0-9.]+)"', text)]
    tele = sum(1 for _ in re.finditer(r'teleport', (d / "sumo_warnings.log").read_text())) if (d / "sumo_warnings.log").exists() else 0
    return [a for a in arr if a >= 0], tele


def matsim_arrivals(d: Path):
    out = []
    with gzip.open(d / "output" / "output_trips.csv.gz", "rt") as f:
        for r in csv.DictReader(f, delimiter=";"):
            out.append(hms(r["dep_time"]) + hms(r["trav_time"]))
    ev = d / "output" / "output_events.xml.gz"
    stuck = 0
    if ev.exists():
        with gzip.open(ev, "rt") as f:
            stuck = sum(line.count('type="stuckAndAbort"') for line in f)
    return out, stuck


def main():
    w = Path(sys.argv[1])
    print(f"{'config':20s} {'speed':>6s} {'lanes':>5s} | {'measured':>8s} {'nominal':>8s} {'ratio':>6s} | arrivals in window, extra")
    for cfg in ("discharge_B0_sumo", "discharge_C2_sumo", "discharge_B0_matsim", "discharge_C2_matsim"):
        engine = cfg.split("_")[-1]
        for speed in SPEEDS:
            for lanes in LANES:
                sid = f"corridor_v{round(speed * 100):04d}_l{lanes}"
                d = w / "runs" / cfg / sid / engine / "meso" / "seed_42"
                if not d.exists():
                    print(f"{cfg:20s} {speed:6.2f} {lanes:5d} | missing {d}")
                    continue
                if engine == "sumo":
                    arr, extra = sumo_arrivals(d)
                    extra_txt = f"teleport warnings {extra}"
                    nominal = 3600 / ((1.73 if "C2" in cfg else 1.13) + 7.5 / speed)
                    if "B0" in cfg:
                        extra_txt += f"; jam-to-free rate {3600 / (1.73 + 7.5 / speed):.0f}"
                else:
                    arr, extra = matsim_arrivals(d)
                    extra_txt = f"stuckAndAbort {extra}"
                    nominal = 1800.0 if "B0" in cfg else 3600 / (1.73 + 7.5 / speed)
                n = sum(1 for a in arr if T0 <= a < T1)
                q = n / lanes
                print(f"{cfg:20s} {speed:6.2f} {lanes:5d} | {q:8.0f} {nominal:8.0f} {q / nominal:6.3f} | {n}, {extra_txt}")


if __name__ == "__main__":
    main()

"""Fixed-network sweep (T-ITS revision, E2): where Chicago's reversed gap comes from, from the existing outputs only (no new runs).

At 25k-100k trips, by 30:00, SUMO is faster than MATSim in Chicago in every row but C3a, while LA and NYC go the other way. For each listed level, rows B0 and C2, seed 42 (C2 has no spread between seeds), on the trips both engines finished by 30:00:
  split     waiting to enter (SUMO departDelay, MATSim wait_time) and the rest (time on the network), each engine's mean, MATSim corrected for its free-flow rounding
  by group  the corrected ratio by departure time, by free-flow time (thirds), and by whether the trip finished by 10:00 in both engines
And per network, from the city's compiled SUMO net and the level's routes, weighted by traversals: the share leaving an edge whose last segment SUMO splits into one queue per lane (more than one lane and more than one successor), the share on multi-lane edges, and the share on short edges.
Plain Python with numpy on the host. Usage: python3 chicago_gap.py
"""
import csv, gzip, re, sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from sweep_common import A, END_10, END_30, NETWORK  # noqa: E402

LEVELS = ["sweep_chicago_r15_025k_car", "sweep_chicago_r15_050k_car", "sweep_chicago_r15_100k_car", "sweep_la_r10_025k_car", "la_50k_car", "sweep_la_r10_100k_car",
          "sweep_nyc_r20_025k_car", "sweep_nyc_r20_050k_car", "sweep_nyc_r20_100k_car"]
ROWS = {"B0": ("ladder_B0_sumo", "ladder_B0_matsim"), "C2": ("ladder_C2_sumo", "ladder_C2_matsim")}
NET_LANE = re.compile(r'<lane id="([^":]+)_\d+" index="\d+" [^>]*length="([^"]+)"')
NET_CONNECTION = re.compile(r'<connection from="([^":]+)" to="([^"]+)" fromLane="\d+"')
DEP_BINS = [(0, 27000, "before 07:30"), (27000, 27600, "07:30-07:40"), (27600, 28200, "07:40-07:50"), (28200, 99999, "07:50 or later")]


def table(path, cols):
    with gzip.open(path, "rt") as f:
        r = csv.DictReader(f)
        rows = list(r)
    return {c: np.array([float(x[c]) if x[c] != "" else np.nan for x in rows]) for c in cols}, [x["trip"] for x in rows]


def net_structure(city):
    lanes, length, succ = defaultdict(int), {}, defaultdict(set)
    with open(A.parent / "one_net/nets" / f"{city}.net.xml") as f:
        for line in f:
            s = line.lstrip()
            if s.startswith("<lane "):
                m = NET_LANE.match(s)
                if m:
                    lanes[m.group(1)] += 1
                    length[m.group(1)] = float(m.group(2))
            elif s.startswith("<connection "):
                m = NET_CONNECTION.match(s)
                if m:
                    succ[m.group(1)].add(m.group(2))
    return lanes, length, succ


def ratio(s, m, mask):
    return s[mask].mean() / m[mask].mean() if mask.any() else float("nan")


nets = {}
print("== waiting to enter and time on the network, trips both finished by 30:00, seed 42")
print(f"{'level':30}{'row':4}{'trips':>8}{'ratio':>7}{'SUMO wait':>10}{'MATSim wait':>12}{'SUMO net':>10}{'MATSim net':>11}{'net ratio':>10}")
groups = []
for scen in LEVELS:
    st, trips = table(A / "tables/static" / f"{scen}.csv.gz", ["sched_dep", "ff_exact", "ff_matsim", "route_len", "n_links"])
    offset = st["ff_matsim"] - st["ff_exact"]
    for row, (scfg, mcfg) in ROWS.items():
        s, ts = table(A / "tables/runs" / f"{scfg}__{scen}__s42.csv.gz", ["status", "tt", "depart_delay"])
        m, tm = table(A / "tables/runs" / f"{mcfg}__{scen}__s42.csv.gz", ["status", "tt", "wait"])
        if ts != trips or tm != trips:
            raise SystemExit(f"{scen} {row}: row order differs from the static table")
        ds = (s["status"] == 1) & (st["sched_dep"] + s["tt"] <= END_30)
        dm = (m["status"] == 1) & (st["sched_dep"] + m["tt"] <= END_30)
        both = ds & dm
        mc = m["tt"] - offset
        s_net, m_net = s["tt"] - s["depart_delay"], mc - m["wait"]
        print(f"{scen:30}{row:4}{both.sum():8d}{ratio(s['tt'], mc, both):7.3f}{s['depart_delay'][both].mean():10.1f}{m['wait'][both].mean():12.1f}{s_net[both].mean():10.1f}{m_net[both].mean():11.1f}{ratio(s_net, m_net, both):10.3f}")
        early = both & (st["sched_dep"] + s["tt"] <= END_10) & (st["sched_dep"] + m["tt"] <= END_10)
        cuts = np.quantile(st["ff_exact"][both], [1 / 3, 2 / 3])
        parts = [("finished by 10:00 in both", early), ("finished after 10:00 in one or both", both & ~early)]
        parts += [(f"departs {name}", both & (st["sched_dep"] >= lo) & (st["sched_dep"] < hi)) for lo, hi, name in DEP_BINS]
        parts += [("free-flow time, shortest third", both & (st["ff_exact"] <= cuts[0])), ("free-flow time, middle third", both & (st["ff_exact"] > cuts[0]) & (st["ff_exact"] <= cuts[1])),
                  ("free-flow time, longest third", both & (st["ff_exact"] > cuts[1]))]
        for name, mask in parts:
            groups.append((scen, row, name, int(mask.sum()), mask.sum() / max(both.sum(), 1), ratio(s["tt"], mc, mask), s["tt"][mask].mean() if mask.any() else float("nan"), mc[mask].mean() if mask.any() else float("nan"),
                           st["ff_exact"][mask].mean() if mask.any() else float("nan")))

print()
print("== corrected ratio by group (share = of the trips both finished by 30:00)")
print(f"{'level':30}{'row':4}{'group':38}{'trips':>8}{'share':>7}{'ratio':>7}{'SUMO s':>9}{'MATSim s':>9}{'free-flow s':>12}")
for g in groups:
    print(f"{g[0]:30}{g[1]:4}{g[2]:38}{g[3]:8d}{g[4]:7.3f}{g[5]:7.3f}{g[6]:9.0f}{g[7]:9.0f}{g[8]:12.0f}")

print()
print("== network structure on the routes driven, weighted by traversals (city net)")
print(f"{'level':30}{'per-lane queues':>16}{'multi-lane':>11}{'under 50 m':>11}{'50-100 m':>9}{'mean length m':>14}{'mean lanes':>11}")
for scen in LEVELS:
    city = NETWORK[scen]
    if city not in nets:
        nets[city] = net_structure(city)
    lanes, length, succ = nets[city]
    n = mq = ml = short = mid = 0
    tot_len = tot_lanes = 0.0
    with gzip.open(A / "tables/routes" / f"{scen}.csv.gz", "rt") as f:
        for r in csv.DictReader(f):
            edges = r["edges"].split()
            for i, e in enumerate(edges):
                n += 1
                k = lanes[e]
                ml += k > 1
                mq += k > 1 and len(succ[e]) > 1 and i < len(edges) - 1
                short += length[e] < 50
                mid += 50 <= length[e] < 100
                tot_len += length[e]
                tot_lanes += k
    print(f"{scen:30}{mq / n:16.3f}{ml / n:11.3f}{short / n:11.3f}{mid / n:9.3f}{tot_len / n:14.1f}{tot_lanes / n:11.2f}")

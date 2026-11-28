"""Chicago's reversed gap (T-ITS revision, E2): where SUMO's per-lane queues save time, at Chicago 50k, C2, seed 42.

Plain Python on the host. Reads the edgeData of the two runs from mq_where.sbatch (per-lane queues on and off) and Chicago's network. Checks first that the run with per-lane queues on reproduces the one-network tripinfo byte for byte, so the edgeData output changed nothing. Then:
  edges      vehicle-seconds on each edge (sampledSeconds) with the option off minus on, largest first, with each edge's lanes, successors, length, speed, distance from the city centre the generator used (the Loop), and how its lanes are split among the moves it carries
  trips      the corrected SUMO/MATSim ratio by free-flow third and departure time, with per-lane queues on and off (one queue)
Usage: python3 mq_where.py
"""
import csv, gzip, hashlib, math, re, sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_common import A, END_30, W  # noqa: E402

S = "sweep_chicago_r15_050k_car"
D = W / "diag_mq"
EDGE = re.compile(r'<edge id="([^"]+)"([^>]*)/?>')
ATTR = re.compile(r'(\w+)="([^"]*)"')
TRIP = re.compile(r'<tripinfo id="veh_([^"]+)".* departDelay="([^"]+)" arrival="([^"]+)".* duration="([^"]+)"')


def body(path):
    h, on = hashlib.md5(), False
    with open(path, "rb") as f:
        for line in f:
            on = on or line.lstrip().startswith(b"<tripinfos")
            if on:
                h.update(line)
    return h.hexdigest()


def edgedata(path):
    out = {}
    with open(path) as f:
        for line in f:
            m = EDGE.search(line)
            if m and "sampledSeconds" in m.group(2):
                out[m.group(1)] = {k: float(v) for k, v in ATTR.findall(m.group(2)) if k != "id"}
    return out


def network():
    """Lanes, length, speed and the end junction's (lon, lat) per normal edge, and each edge's moves. The net is built with --proj.plain-geo, so a
    junction's x and y are degrees shifted by netOffset; lane shapes are not usable as coordinates, and lengths come from the bundle."""
    lanes, info, moves, junction, ends = defaultdict(int), {}, defaultdict(lambda: defaultdict(set)), {}, {}
    offset = (0.0, 0.0)
    with open(W / "one_net/nets/chicago.net.xml") as f:
        for line in f:
            s = line.lstrip()
            if s.startswith("<location "):
                offset = tuple(map(float, dict(ATTR.findall(s))["netOffset"].split(",")))
            elif s.startswith("<edge ") and "function=" not in s:
                a = dict(ATTR.findall(s))
                ends[a["id"]] = a["to"]
            elif s.startswith("<lane ") and not s.startswith('<lane id=":'):
                a = dict(ATTR.findall(s))
                e = a["id"].rsplit("_", 1)[0]
                lanes[e] += 1
                info[e] = (float(a["length"]), float(a["speed"]))
            elif s.startswith("<connection ") and not s.startswith('<connection from=":'):
                a = dict(ATTR.findall(s))
                moves[a["from"]][a["to"]].add(int(a["fromLane"]))
            elif s.startswith("<junction ") and 'type="internal"' not in s:
                a = dict(ATTR.findall(s))
                junction[a["id"]] = (float(a["x"]) - offset[0], float(a["y"]) - offset[1])
    return lanes, {e: (*info[e], junction[ends[e]]) for e in info}, moves


CENTRE = (-87.6298, 41.8781)  # generate.py's centre for Chicago, the Loop


def km(a, b):
    """Distance between two (lon, lat) points, equirectangular."""
    return math.hypot((a[0] - b[0]) * 111.32 * math.cos(math.radians(b[1])), (a[1] - b[1]) * 110.57)


ctrl = D / "edon" / S / "tripinfo.xml"
orig = W / "one_net/runs/ladder_C2_sumo" / S / "sumo/meso/seed_42/tripinfo.xml"
print(f"control: tripinfo with edgeData output {'identical to' if body(ctrl) == body(orig) else 'DIFFERENT FROM'} the one-network run")
on, off = edgedata(D / "edon" / S / "edgedata.xml"), edgedata(D / "edoff" / S / "edgedata.xml")
lanes, info, moves = network()
total_on, total_off = sum(v["sampledSeconds"] for v in on.values()), sum(v["sampledSeconds"] for v in off.values())
print(f"vehicle-hours on the network: per-lane queues {total_on / 3600:,.0f}, one queue {total_off / 3600:,.0f}, difference {(total_off - total_on) / 3600:,.0f}")
diff = sorted(((off.get(e, {}).get("sampledSeconds", 0) - on.get(e, {}).get("sampledSeconds", 0), e) for e in set(on) | set(off)), reverse=True)
top = diff[:25]
share = sum(d for d, _ in diff[:25]) / (total_off - total_on)
print(f"the 25 edges with the largest increase hold {100 * share:.1f}% of it; the 100 largest {100 * sum(d for d, _ in diff[:100]) / (total_off - total_on):.1f}%; edges with any increase {sum(1 for d, _ in diff if d > 0)}")
print(f"{'edge':10}{'extra veh-h':>12}{'on veh-h':>10}{'lanes':>6}{'moves':>6}{'length m':>9}{'speed m/s':>10}{'km from centre':>15}  lanes per move (to: lanes)")
for d, e in top:
    length, speed, end = info[e]
    dist = km(end, CENTRE)
    split = ", ".join(f"{to}: {sorted(ls)}" for to, ls in sorted(moves[e].items()))
    print(f"{e:10}{d / 3600:12.0f}{on.get(e, {}).get('sampledSeconds', 0) / 3600:10.0f}{lanes[e]:6d}{len(moves[e]):6d}{length:9.0f}{speed:10.1f}{dist:15.1f}  {split}")

print()
print("trips: corrected SUMO/MATSim ratio on trips both finished by 30:00, per-lane queues on and off")
def read(path):
    with gzip.open(path, "rt") as f:
        return {r["trip"]: r for r in csv.DictReader(f)}
st = read(A / "tables/static" / f"{S}.csv.gz")
s_on, mat = read(A / "tables/runs" / f"ladder_C2_sumo__{S}__s42.csv.gz"), read(A / "tables/runs" / f"ladder_C2_matsim__{S}__s42.csv.gz")
s_off = {}
with open(D / "edoff" / S / "tripinfo.xml") as f:
    for line in f:
        m = TRIP.search(line)
        if m and float(m.group(3)) >= 0:
            s_off[m.group(1)] = round(float(m.group(4)) + float(m.group(2)), 2)
def done(t, tt):
    return tt is not None and int(st[t]["sched_dep"]) + tt <= END_30
rows = []
for t, r in st.items():
    a = float(s_on[t]["tt"]) if s_on[t]["status"] == "1" else None
    b = s_off.get(t)
    m = float(mat[t]["tt"]) - (float(r["ff_matsim"]) - float(r["ff_exact"])) if mat[t]["status"] == "1" else None
    if done(t, a) and done(t, b) and m is not None and int(r["sched_dep"]) + float(mat[t]["tt"]) <= END_30:
        rows.append((float(r["ff_exact"]), int(r["sched_dep"]), a, b, m))
ff = sorted(x[0] for x in rows)
cut1, cut2 = ff[len(ff) // 3], ff[2 * len(ff) // 3]
groups = [("all", lambda x: True), ("free-flow time, shortest third", lambda x: x[0] <= cut1), ("free-flow time, middle third", lambda x: cut1 < x[0] <= cut2),
          ("free-flow time, longest third", lambda x: x[0] > cut2), ("departs before 07:40", lambda x: x[1] < 27600), ("departs 07:40-07:50", lambda x: 27600 <= x[1] < 28200),
          ("departs 07:50 or later", lambda x: x[1] >= 28200)]
print(f"{'group':34}{'trips':>8}{'per-lane':>10}{'one queue':>10}{'SUMO s, per-lane':>17}{'one queue':>10}{'MATSim s':>9}")
for name, keep in groups:
    g = [x for x in rows if keep(x)]
    a, b, m = sum(x[2] for x in g) / len(g), sum(x[3] for x in g) / len(g), sum(x[4] for x in g) / len(g)
    print(f"{name:34}{len(g):8d}{a / m:10.3f}{b / m:10.3f}{a:17.0f}{b:10.0f}{m:9.0f}")

"""E1 step 4, part 1 (T-ITS revision, 2026-10-22): MATSim checks on the rev2 runs.

Usage: python3 matsim_checks.py <runs root> <scenario> [<seed>]   (default seed 42)

(a) Route identity: for every trip, the links MATSim drives (plan route minus the start link,
    which the agent leaves from its end without driving it) must equal the SUMO route edges.
    Inputs come from the B0 runs: ladder_B0_matsim/<s>/matsim/meso/seed_N/plans.xml and
    ladder_B0_sumo/<s>/sumo/meso/seed_N/routes.rou.xml.
(b) Free-flow timing, read from the B0 MATSim events: the time each vehicle spends on each
    driven link ("entered link" to "left link", and "entered link" to "arrival" on the last
    link) against fft = length / freespeed, tested for ceil(fft), floor(fft) + 1, floor(fft),
    round(fft); and the departure wait ("departure" to "vehicle enters traffic").
(c) Trip-level free-flow formula, on trips that saw no delay anywhere (every link at the
    dominant rule and no departure wait), tested against MATSim's own trav_time.
"""
import csv, gzip, math, sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

root, scen = Path(sys.argv[1]), sys.argv[2]
seed = sys.argv[3] if len(sys.argv) > 3 else "42"
mdir = root / "ladder_B0_matsim" / scen / "matsim/meso" / f"seed_{seed}"
sdir = root / "ladder_B0_sumo" / scen / "sumo/meso" / f"seed_{seed}"

fft = {}
for ev, el in ET.iterparse(mdir / "network.xml"):
    if el.tag == "link":
        fft[el.get("id")] = float(el.get("length")) / float(el.get("freespeed"))
        el.clear()

sumo = {}
for ev, el in ET.iterparse(sdir / "routes.rou.xml"):
    if el.tag == "vehicle":
        sumo[el.get("id")] = el.find("route").get("edges").split()
        el.clear()

plan = {}
for ev, el in ET.iterparse(mdir / "plans.xml"):
    if el.tag == "person":
        r = el.find("plan/leg/route")
        if r is not None:
            plan[el.get("id")] = r.text.split()
        el.clear()

def trip_of_person(pid): return pid[len("person_"):]
def trip_of_vehicle(vid): return vid[len("veh_"):] if vid.startswith("veh_") else vid
sumo_by_trip = {trip_of_vehicle(v): e for v, e in sumo.items()}
same = diff = missing = 0
for pid, p in plan.items():
    s = sumo_by_trip.get(trip_of_person(pid))
    if s is None:
        missing += 1
    elif p[1:] == s:
        same += 1
    else:
        diff += 1
print(f"== {scen} seed {seed}: {len(plan)} MATSim plans, {len(sumo)} SUMO vehicles (example SUMO id {next(iter(sumo))})")
print(f"(a) driven links (plan minus start link) == SUMO route edges: {same}; differ: {diff}; no SUMO vehicle: {missing}")

dep, enter_traffic, arr = {}, {}, {}
entered = {}
link_obs = []            # (link, observed seconds, is_last_link)
per_trip_links = {}
with gzip.open(mdir / "output/output_events.xml.gz", "rt") as f:
    for ev, el in ET.iterparse(f):
        if el.tag != "event":
            continue
        t, tm = el.get("type"), float(el.get("time"))
        if t == "departure":
            dep[el.get("person")] = tm
        elif t == "vehicle enters traffic":
            enter_traffic[el.get("person")] = tm
        elif t == "entered link":
            entered[el.get("vehicle")] = (el.get("link"), tm)
        elif t == "left link":
            v = el.get("vehicle"); e = entered.get(v)
            if e and e[0] == el.get("link"):
                link_obs.append((e[0], tm - e[1], False))
                per_trip_links.setdefault(v, []).append((e[0], tm - e[1], False))
        elif t == "arrival":
            p = el.get("person"); arr[p] = tm
            e = entered.get(p)
            if e:
                link_obs.append((e[0], tm - e[1], True))
                per_trip_links.setdefault(p, []).append((e[0], tm - e[1], True))
        el.clear()

rules = {"ceil": lambda x: math.ceil(x), "floor+1": lambda x: math.floor(x) + 1,
         "floor": lambda x: math.floor(x), "round": lambda x: round(x)}
for last in (False, True):
    obs = [(l, o) for l, o, is_last in link_obs if is_last == last]
    shares = {k: sum(o == fn(fft[l]) for l, o in obs) / len(obs) for k, fn in rules.items()}
    print(f"(b) {'last link (enter -> arrival)' if last else 'other links (enter -> leave)'}: n={len(obs)}; "
          + ", ".join(f"{k} {v:.3f}" for k, v in shares.items()))
waits = Counter(min(enter_traffic[p] - dep[p], 99) for p in dep if p in enter_traffic)
print(f"(b) departure wait (s): {dict(sorted(waits.items())[:8])}")

# (c) trips with no delay anywhere, using the dominant rule for each link kind
def best(last):
    obs = [(l, o) for l, o, is_last in link_obs if is_last == last]
    return max(rules, key=lambda k: sum(o == rules[k](fft[l]) for l, o in obs))
r_mid, r_last = best(False), best(True)
trav = {}
with gzip.open(mdir / "output/output_trips.csv.gz", "rt") as f:
    for row in csv.DictReader(f, delimiter=";"):
        h, m, s = row["trav_time"].split(":")
        trav[row["person"]] = int(h) * 3600 + int(m) * 60 + int(s)
free = []
for p, links in per_trip_links.items():
    if p not in dep or enter_traffic.get(p) != dep[p] or p not in trav:
        continue
    ok = all(o == rules[r_last if last else r_mid](fft[l]) for l, o, last in links)
    if ok:
        free.append(p)
cands = {
    f"1 + sum {r_mid}(all route links but last) + {r_last}(last)":
        lambda P: 1 + sum(rules[r_mid](fft[l]) for l in P[1:-1]) + rules[r_last](fft[P[-1]]),
    "1 + sum ceil(all route links)": lambda P: 1 + sum(math.ceil(fft[l]) for l in P[1:]),
    "sum ceil(all route links)": lambda P: sum(math.ceil(fft[l]) for l in P[1:]),
}
print(f"(c) dominant rules: other links {r_mid}, last link {r_last}; delay-free trips: {len(free)} of {len(trav)}")
for name, fn in cands.items():
    res = [trav[p] - fn(plan[p]) for p in free]
    print(f"    {name:62s} exact {sum(r == 0 for r in res)}/{len(res)}  mean resid {sum(res) / max(1, len(res)):+.3f}")

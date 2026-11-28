#!/usr/bin/env python3
"""E3 follow-up (T-ITS revision, 2026-11-28): what MATSim's re-routed trips use. Read only; standard library only; run with the
system python3 on Cardinal next to e3_analysis.py, whose readers it imports:  python3 -B e3_route_checks.py <report.txt>

MATSim 15's network has no turn restrictions, while the shared routes respect the bundle's (network.xml turn_restriction). For each
E3 run, on the shared routes (plans.xml) and on the routes driven at the last iteration (output_plans.xml.gz, selected plans):
  banned moves   consecutive links that a restriction bans (the rule of dtalite_e5/e5_compare.py: a banned pair, or a from-link
                 with only_* restrictions and a to-link outside them), and the trips with at least one
  U-turns        a link followed by the link back between the same two nodes
  road types     vehicle-km by the bundle's OSM highway type over the driven links (all but the start link)
and, at the last iteration, MATSim's mean travel time and the corrected SUMO/MATSim ratio (E1's SUMO run, 30:00) with and without the
trips that use a banned move.
"""
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import e3_analysis as e3  # noqa: E402

BUNDLES = e3.HOME / "SimForge_rev3" / "scenarios"


def read_bundle(tier):
    links, banned, only, kind = {}, set(), defaultdict(set), {}
    for _, el in ET.iterparse(str(BUNDLES / tier / "network.xml")):
        if el.tag == "link":
            links[el.get("id")] = (el.get("from"), el.get("to"), float(el.get("length")), el.get("highway_type"))
            el.clear()
        elif el.tag == "turn_restriction":
            a, b, t = el.get("from_link"), el.get("to_link"), el.get("type", "")
            if t.startswith("only_"):
                only[a].add(b)
            else:
                banned.add((a, b))
                kind[(a, b)] = t
            el.clear()
    return links, banned, only, kind


def route_stats(plans, trips, links, banned, only, restriction_type):
    """Banned moves and U-turns, split by position: "start" is the move from MATSim's start link onto the first driven link (SUMO's
    route begins at that driven link, and a MATSim vehicle enters the network at the start link's end), "driven" any later move."""
    hit, n_banned, n_uturn, uturn_trips, vkm = set(), Counter(), Counter(), Counter(), Counter()
    kinds = Counter()
    for t in trips:
        r = plans[t][0]
        u = Counter()
        for i, (a, b) in enumerate(zip(r, r[1:])):
            pos = "start" if i == 0 else "driven"
            if (a, b) in banned or (a in only and b not in only[a]):
                n_banned[pos] += 1
                kinds[(pos, restriction_type.get((a, b), "only_* (to-link outside)"))] += 1
                if pos == "driven":
                    hit.add(t)
            if links[b][0] == links[a][1] and links[b][1] == links[a][0]:
                u[pos] += 1
        for pos in u:
            n_uturn[pos] += u[pos]
            uturn_trips[pos] += 1
        for e in r[1:]:
            vkm[links[e][3]] += links[e][2] / 1000
    return hit, n_banned, n_uturn, uturn_trips, vkm, kinds


def check(run):
    cfg, tier, seed, name, last = run
    d = e3.E3 / name / tier / "matsim" / "meso" / f"seed_{seed}"
    links, banned, only, kind = read_bundle(tier)
    static = e3.read_table(e3.E1 / "static" / f"{tier}.csv.gz")
    trips = sorted(static)
    sched = {t: float(static[t]["sched_dep"]) for t in trips}
    e1s = e3.read_table(e3.E1 / "runs" / f"ladder_{cfg}_sumo__{tier}__s{seed}.csv.gz")
    _, fft = e3.read_network(d / "network.xml")
    p0 = e3.read_plans(d / "plans.xml")
    pN = e3.read_plans(d / "output" / "output_plans.xml.gz")
    tN = e3.read_trips(d / "output" / "ITERS" / f"it.{last}" / f"{last}.trips.csv.gz")
    out = [f"== {cfg} {tier} seed {seed}: {len(banned)} banned pairs and {len(only)} only-type links in the bundle"]
    vk = {}
    for label, plans in (("shared routes", p0), (f"it.{last} routes", pN)):
        hit, nb, nu, ut, vkm, kinds = route_stats(plans, trips, links, banned, only, kind)
        vk[label] = vkm
        out.append(f"  {label}: banned moves at the start {nb['start']}, on driven links {nb['driven']} (trips with one {len(hit)}, "
                   f"{100 * len(hit) / len(trips):.2f}%); U-turns at the start {nu['start']} ({ut['start']} trips), on driven links "
                   f"{nu['driven']} ({ut['driven']} trips, {100 * ut['driven'] / len(trips):.2f}%); vehicle-km {sum(vkm.values()):.0f}")
        out.append("    banned moves by restriction type: " + ", ".join(f"{p} {k} {v}" for (p, k), v in sorted(kinds.items())))
        if label != "shared routes":
            banned_trips = hit
    total0, totalN = sum(vk["shared routes"].values()), sum(vk[f"it.{last} routes"].values())
    types = sorted(set(vk["shared routes"]) | set(vk[f"it.{last} routes"]), key=lambda h: -vk["shared routes"].get(h, 0))
    out.append("  vehicle-km share by highway type, shared -> it.%d: " % last + "; ".join(
        f"{h} {100 * vk['shared routes'].get(h, 0) / total0:.1f} -> {100 * vk[f'it.{last} routes'].get(h, 0) / totalN:.1f}%"
        for h in types if max(vk["shared routes"].get(h, 0) / total0, vk[f"it.{last} routes"].get(h, 0) / totalN) >= 0.005))

    def done_m(t):
        return t in tN and sched[t] + tN[t][1] <= e3.END

    def done_s(t):
        return e1s[t]["status"] == "1" and sched[t] + float(e1s[t]["tt"]) <= e3.END

    off = {}
    for t in trips:
        ex, ms = e3.ff_times(pN[t][0][1:], fft)
        off[t] = ms - ex
    for label, keep in (("all trips", lambda t: True), ("without banned-move trips", lambda t: t not in banned_trips),
                        ("banned-move trips only", lambda t: t in banned_trips)):
        both = [t for t in trips if keep(t) and done_s(t) and done_m(t)]
        if not both:
            out.append(f"  it.{last}, {label}: no trips")
            continue
        sm = e3.mean(float(e1s[t]["tt"]) for t in both)
        mm = e3.mean(tN[t][1] for t in both)
        mc = e3.mean(tN[t][1] - off[t] for t in both)
        out.append(f"  it.{last}, {label}: matched {len(both)}, SUMO mean {sm:.1f} s, MATSim mean {mm:.1f} s, corrected ratio {sm / mc:.4f}")
    return "\n".join(out)


def main():
    with Pool(len(e3.RUNS)) as pool:
        blocks = pool.map(check, e3.RUNS)
    text = "E3 route checks: banned moves, U-turns and road types of MATSim's routes at the last iteration\n\n" + "\n\n".join(blocks) + "\n"
    Path(sys.argv[1]).write_text(text)
    print(text)


if __name__ == "__main__":
    main()

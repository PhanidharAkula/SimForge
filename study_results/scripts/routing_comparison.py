"""How far are SimForge's BFS routes from fastest routes? (T-ITS revision, 2026-10-20)

For each scenario, the BFS routes come from SimForge's own function
(adapters.common.canonical_routes.compute_canonical_routes, same graph, same turn restrictions,
same tie-breaks), so they are exactly the routes the engines drove. The fastest route is a
Dijkstra on free-flow travel time (link length / speed limit) over the same SCC-filtered graph
with the same turn restrictions and the same fallback (unrestricted search when no
restriction-respecting path exists), i.e. the route a travel-time router would pick at free flow.

Also measured: how much of each route runs on links that OpenStreetMap does not open to cars.

Usage: python routing_comparison.py <scenario> [<sample size>] [--root DIR] [--algorithm bfs|fastest]
(run from the repo root). --root is the folder holding the bundles (default scenarios); --algorithm
picks which SimForge routes are compared with the independent Dijkstra here (default bfs, the
routes the v1 runs drove; "fastest" checks that the new default routes are the fastest ones).
"""
import heapq, random, statistics as st, sys
import xml.etree.ElementTree as ET
from pathlib import Path

NON_CAR = {"footway", "pedestrian", "cycleway", "steps", "path", "corridor", "bridleway", "platform",
           "elevator", "construction", "proposed", "busway", "ladder"}


def main():
    sys.path.insert(0, ".")
    from adapters.common import feasibility
    from adapters.common.canonical_routes import (
        compute_canonical_routes, _parse_network_for_routing, _scc_filter)
    from pipeline.network.turn_restrictions import parse_turn_restrictions, build_forbidden_moves

    args = sys.argv[1:]
    root, algorithm = Path("scenarios"), "bfs"
    if "--root" in args:
        i = args.index("--root"); root = Path(args[i + 1]); del args[i:i + 2]
    if "--algorithm" in args:
        i = args.index("--algorithm"); algorithm = args[i + 1]; del args[i:i + 2]
    scen = args[0]
    sample_n = int(args[1]) if len(args) > 1 else 0
    sdir = root / scen
    net, dem = sdir / "network.xml", sdir / "demand.csv"

    attrs = {}
    for ev, el in ET.iterparse(net):
        if el.tag == "link":
            attrs[el.get("id")] = (float(el.get("length")), float(el.get("speed_limit")), el.get("highway_type") or "")
            el.clear()
    nodes, adjacency, edge_lookup = _scc_filter(*_parse_network_for_routing(net))
    restrictions = parse_turn_restrictions(net)
    outgoing = {u: [edge_lookup[(u, v)].id for v in vs if (u, v) in edge_lookup] for u, vs in adjacency.items()}
    forbidden = build_forbidden_moves(restrictions, outgoing) if restrictions else {}
    fft = {lid: a[0] / a[1] for lid, a in attrs.items()}

    feasible, _ = feasibility.feasible_trip_ids(net, dem, supported_modes={"car"})
    ids = sorted(feasible)
    if sample_n and sample_n < len(ids):
        ids = sorted(random.Random(42).sample(ids, sample_n))
    od = {}
    import csv
    with dem.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["trip_id"] in feasible:
                od[r["trip_id"]] = (r["origin_node_id"].strip(), r["destination_node_id"].strip())

    bfs = compute_canonical_routes(scenario_dir=sdir, feasible_trip_ids=set(ids), workers=8, progress=False,
                                   algorithm=algorithm)

    def path_links(path):
        return [edge_lookup[(u, v)].id for u, v in zip(path[:-1], path[1:])]

    def dijkstra(origin, dests, use_forbidden):
        """Fastest routes from origin to every node in dests over (node, last_link) states."""
        best = {}
        parent = {}
        found = {}
        heap = [(0.0, 0, origin, None)]
        best[(origin, None)] = 0.0
        k = 1
        while heap and len(found) < len(dests):
            c, _, node, last = heapq.heappop(heap)
            if c > best.get((node, last), float("inf")):
                continue
            if node in dests and node not in found:
                found[node] = (node, last)
            bad = forbidden.get((node, last), ()) if (use_forbidden and last is not None) else ()
            for nxt in adjacency.get(node, []):
                link = edge_lookup.get((node, nxt))
                if link is None or link.id in bad:
                    continue
                nc = c + fft[link.id]
                s = (nxt, link.id)
                if nc < best.get(s, float("inf")):
                    best[s] = nc
                    parent[s] = (node, last)
                    heapq.heappush(heap, (nc, k, nxt, link.id))
                    k += 1
        out = {}
        for d, s in found.items():
            p = [s[0]]
            while s in parent:
                s = parent[s]
                p.append(s[0])
            out[d] = p[::-1]
        return out

    by_origin = {}
    for t in ids:
        by_origin.setdefault(od[t][0], set()).add(od[t][1])
    fastest = {}
    fallback = 0
    for o, ds in by_origin.items():
        res = dijkstra(o, ds, use_forbidden=bool(forbidden))
        missing = ds - set(res)
        if missing:
            fallback += len(missing)
            res.update(dijkstra(o, missing, use_forbidden=False))
        for t in ids:
            if od[t][0] == o:
                fastest[t] = res.get(od[t][1])

    rows = []
    for t in ids:
        b, f = bfs.get(t), fastest.get(t)
        if not b or not f or len(b) < 2:
            continue
        bl, fl = path_links(b), path_links(f)
        tb, tf = sum(fft[l] for l in bl), sum(fft[l] for l in fl)
        db, df = sum(attrs[l][0] for l in bl), sum(attrs[l][0] for l in fl)
        nb = sum(attrs[l][0] for l in bl if attrs[l][2] in NON_CAR)
        nf = sum(attrs[l][0] for l in fl if attrs[l][2] in NON_CAR)
        rows.append((b == f, tb, tf, db, df, len(bl), len(fl), nb, nf))

    n = len(rows)
    rt = [r[1] / r[2] for r in rows]
    rd = [r[3] / r[4] for r in rows]
    print(f"== {scen} ({root}, SimForge routes: {algorithm}): {n} trips compared ({'all feasible' if not sample_n else f'random sample of {sample_n}'}), "
          f"{len(restrictions)} turn restrictions, {fallback} fastest-route fallbacks")
    print(f"  identical route: {sum(r[0] for r in rows)} ({100 * sum(r[0] for r in rows) / n:.1f}%)")
    print(f"  BFS / fastest free-flow time: mean {st.mean(rt):.3f}, median {st.median(rt):.3f}, "
          f"total {sum(r[1] for r in rows) / sum(r[2] for r in rows):.3f}; share > 1.10: {sum(x > 1.10 for x in rt) / n:.3f}, "
          f"> 1.25: {sum(x > 1.25 for x in rt) / n:.3f}, > 1.50: {sum(x > 1.5 for x in rt) / n:.3f}, > 2: {sum(x > 2 for x in rt) / n:.3f}; "
          f"below 1 (BFS faster): {sum(x < 0.999 for x in rt)}")
    print(f"  BFS / fastest distance: mean {st.mean(rd):.3f}, median {st.median(rd):.3f}, total {sum(r[3] for r in rows) / sum(r[4] for r in rows):.3f}")
    print(f"  mean free-flow time: BFS {st.mean(r[1] for r in rows):.1f} s, fastest {st.mean(r[2] for r in rows):.1f} s; "
          f"mean links: BFS {st.mean(r[5] for r in rows):.1f}, fastest {st.mean(r[6] for r in rows):.1f}")
    print(f"  share of route length on non-car links: BFS {sum(r[7] for r in rows) / sum(r[3] for r in rows):.3f}, "
          f"fastest {sum(r[8] for r in rows) / sum(r[4] for r in rows):.3f}; trips using any non-car link: "
          f"BFS {sum(r[7] > 0 for r in rows) / n:.3f}, fastest {sum(r[8] > 0 for r in rows) / n:.3f}")
    scc_links = {link.id for link in edge_lookup.values()}
    nc_links = sum(1 for l in scc_links if attrs[l][2] in NON_CAR)
    print(f"  network (largest SCC): {len(scc_links)} links, {nc_links} ({100 * nc_links / len(scc_links):.1f}%) on non-car types, "
          f"{sum(attrs[l][0] for l in scc_links if attrs[l][2] in NON_CAR) / sum(attrs[l][0] for l in scc_links):.3f} of link length")


if __name__ == "__main__":
    main()

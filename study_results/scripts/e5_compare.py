"""E5 (T-ITS revision): DTALite on the rerun bundles against E1's SUMO and MATSim B0 runs.

For each tier with a DTALite result (seed 42), the measures fixed in ../dtalite_rerun_design_2026-11-28.md:
  * DTALite: OD rows, assigned volume, volume-weighted mean travel time, the mean free-flow time and length of its paths.
  * SUMO and MATSim B0 (E1: SUMO rev3, MATSim rev2, seeds 42-46, 30:00): completion and mean travel time over each engine's
    completed trips, travel time from the scheduled departure, as in E1's per_engine.csv; MATSim also with its per-link rounding
    removed (tt - (ff_matsim - ff_exact)).
  * Ratios of means: DTALite/MATSim (raw, as the paper's script computed it, and corrected) and DTALite/SUMO.
  * KS distance between DTALite's distribution and each engine's, with the paper's expansion (each path repeated round(volume)
    times, travel_time > 0) and, as a check, with DTALite's volumes as weights; critical value at alpha 0.05.
  * Free-flow check: per origin-destination pair, DTALite's volume-weighted path free-flow time against the mean exact free-flow
    time of the shared routes of the trips with that pair.
  * Turn restrictions: the share of DTALite's volume on paths that use a movement network.xml bans, and a continuity check of
    every path (each link starts where the previous one ends), which also confirms that agent.csv's link ids are link.csv's.
Standard library only, so it runs with any Python 3 on Cardinal. Usage:
  python3 e5_compare.py <dtalite runs dir> <bundles dir> <E1 e1_step4 dir> <runspec>/<scenario> ... (a bare scenario means runspec dtalite_<tier>)
"""
import bisect
import csv
import gzip
import math
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

END = 108000  # 30:00
SEEDS = [42, 43, 44, 45, 46]
KS_C = 1.358  # alpha 0.05


def read_dtalite(run_dir):
    links = {}
    with open(run_dir / "link.csv", newline="") as f:
        for r in csv.DictReader(f):
            links[r["link_id"]] = (r["from_node_id"], r["to_node_id"], float(r["VDF_fftt1"]) * 60.0, float(r["length"]))
    # Zone ids map back to node ids through node.csv: equal before the zone-id fix (commit e52246b), node id plus one after it.
    node_of_zone = {}
    with open(run_dir / "node.csv", newline="") as f:
        for r in csv.DictReader(f):
            if r["zone_id"]:
                node_of_zone[r["zone_id"]] = r["node_id"]
    rows = []
    with open(run_dir / "agent.csv", newline="") as f:
        for r in csv.DictReader(f):
            rows.append((node_of_zone[r["o_zone_id"]], node_of_zone[r["d_zone_id"]], float(r["volume"]),
                         float(r["travel_time"]) * 60.0, [x for x in r["link_sequence"].split(";") if x != ""]))
    return links, rows


def read_restrictions(network_xml):
    banned, only = set(), defaultdict(set)
    for _, e in ET.iterparse(str(network_xml), events=("end",)):
        if e.tag == "turn_restriction":
            a, b, t = e.get("from_link"), e.get("to_link"), e.get("type", "")
            if t.startswith("only_"):
                only[a].add(b)
            else:
                banned.add((a, b))
            e.clear()
        elif e.tag in ("node", "link"):
            e.clear()
    return banned, only


def read_engine(e1, cfg, scen, seed, static):
    path = e1 / "runs" / f"{cfg}__{scen}__s{seed}.csv.gz"
    tt = {}
    with gzip.open(path, "rt", newline="") as f:
        for r in csv.DictReader(f):
            if r["status"] == "1" and r["tt"] not in ("", "nan"):
                t = float(r["tt"])
                if static[r["trip"]][0] + t <= END:
                    tt[r["trip"]] = t
    return tt


def ks(a_sorted, b_sorted, wa=None):
    """Two-sample KS distance; a may carry weights (wa, same order as a_sorted)."""
    if wa is None:
        wa = [1.0] * len(a_sorted)
    tot_a, tot_b = sum(wa), len(b_sorted)
    cum, i, d = 0.0, 0, 0.0
    xs = sorted(set(a_sorted) | set(b_sorted))
    for x in xs:
        while i < len(a_sorted) and a_sorted[i] <= x:
            cum += wa[i]
            i += 1
        fb = bisect.bisect_right(b_sorted, x) / tot_b
        d = max(d, abs(cum / tot_a - fb))
    return d


def main():
    runs, bundles, e1 = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    for item in sys.argv[4:]:
        # "<runspec>/<scenario>", or a bare scenario for the first runs (runspec dtalite_<tier>)
        spec, scen = item.split("/") if "/" in item else (f"dtalite_{item[:-4]}", item)
        run_dir = runs / spec / scen / "dtalite" / "meso" / "seed_42"
        print(f"===== {spec} / {scen}")
        links, rows = read_dtalite(run_dir)
        vol = sum(r[2] for r in rows)
        dt_mean = sum(r[2] * r[3] for r in rows) / vol
        ff_path = {}
        broken = 0
        for i, (o, d, v, t, seq) in enumerate(rows):
            ff_path[i] = sum(links[l][2] for l in seq if l in links)
            if any(l not in links for l in seq):
                broken += 1
            for a, b in zip(seq, seq[1:]):
                if a in links and b in links and links[a][1] != links[b][0]:
                    broken += 1
                    break
        dt_ff = sum(rows[i][2] * ff_path[i] for i in ff_path) / vol
        dt_len = sum(r[2] * sum(links[l][3] for l in r[4] if l in links) for r in rows) / vol
        print(f"DTALite: {len(rows)} path rows, volume {vol:.1f}, mean travel time {dt_mean:.2f} s, "
              f"mean path free-flow time {dt_ff:.2f} s, mean path length {dt_len:.3f} km, paths broken or unknown links {broken}")

        # turn restrictions (canonical link ids are 'l' + integer)
        banned, only = read_restrictions(bundles / scen / "network.xml")
        bad_vol, bad_rows = 0.0, 0
        for o, d, v, t, seq in rows:
            hit = False
            for a, b in zip(seq, seq[1:]):
                ca, cb = "l" + a, "l" + b
                if (ca, cb) in banned or (ca in only and cb not in only[ca]):
                    hit = True
                    break
            if hit:
                bad_vol += v
                bad_rows += 1
        print(f"turn restrictions in network.xml: {len(banned)} banned pairs, {len(only)} only-type links; "
              f"DTALite paths using a banned move: {bad_rows} rows, {bad_vol:.1f} vehicles ({100 * bad_vol / vol:.3f}% of volume)")

        # static and demand: per-trip free-flow time of the shared route, and its OD pair
        static = {}
        with gzip.open(e1 / "static" / f"{scen}.csv.gz", "rt", newline="") as f:
            for r in csv.DictReader(f):
                static[r["trip"]] = (float(r["sched_dep"]), float(r["ff_exact"]), float(r["ff_matsim"]))
        od_of = {}
        with open(bundles / scen / "demand.csv", newline="") as f:
            for r in csv.DictReader(f):
                od_of[r["trip_id"]] = (r["origin_node_id"].lstrip("n"), r["destination_node_id"].lstrip("n"))
        shared = defaultdict(list)
        for trip, (_, ffx, _) in static.items():
            if trip in od_of:
                shared[od_of[trip]].append(ffx)
        diff_w, diff_v, faster_v, slower_v, matched_v = 0.0, 0.0, 0.0, 0.0, 0.0
        for i, (o, d, v, t, seq) in enumerate(rows):
            s = shared.get((o, d))
            if not s:
                continue
            ref = sum(s) / len(s)
            dlt = ff_path[i] - ref
            diff_w += v * dlt
            diff_v += v
            matched_v += v
            if dlt < -1.0:
                faster_v += v
            elif dlt > 1.0:
                slower_v += v
        print(f"free-flow check on {matched_v:.1f} vehicles with a matching OD pair: DTALite path minus shared route "
              f"{diff_w / diff_v:+.2f} s on average; DTALite's path faster by over 1 s for {100 * faster_v / matched_v:.2f}% "
              f"and slower by over 1 s for {100 * slower_v / matched_v:.2f}% of the volume")

        # engines
        dt_list = sorted(t for (_, _, v, t, _) in rows for _ in range(int(round(v))) if t > 0)
        order = sorted(range(len(rows)), key=lambda i: rows[i][3])
        dt_w_sorted = [rows[i][3] for i in order]
        dt_w = [rows[i][2] for i in order]
        for cfg, label in (("ladder_B0_matsim", "MATSim"), ("ladder_B0_sumo", "SUMO")):
            means, corr, comps, ks_r, ks_w, crit = [], [], [], [], [], []
            for seed in SEEDS:
                tt = read_engine(e1, cfg, scen, seed, static)
                vals = sorted(tt.values())
                means.append(sum(vals) / len(vals))
                comps.append(len(tt) / len(static))
                if label == "MATSim":
                    corr.append(sum(t - (static[k][2] - static[k][1]) for k, t in tt.items()) / len(tt))
                ks_r.append(ks(dt_list, vals))
                ks_w.append(ks(dt_w_sorted, vals, dt_w))
                n, m = len(dt_list), len(vals)
                crit.append(KS_C * math.sqrt((n + m) / (n * m)))
            mu = sum(means) / len(means)
            line = (f"{label} B0: completion {100 * min(comps):.2f}-{100 * max(comps):.2f}%, mean {mu:.2f} s "
                    f"({min(means):.2f}-{max(means):.2f}); DTALite/{label} {dt_mean / mu:.4f}")
            if corr:
                mc = sum(corr) / len(corr)
                line += f"; corrected mean {mc:.2f} s, DTALite/{label} corrected {dt_mean / mc:.4f}"
            line += (f"; KS {sum(ks_r) / 5:.4f} (weighted {sum(ks_w) / 5:.4f}) against critical {sum(crit) / 5:.4f}")
            print(line)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""E3 follow-up (T-ITS revision, 2026-11-28): SUMO on MATSim's replanned routes at la_50k (../../rerun_plan_e3f/PLAN.md).

Read only; standard library only; run with the system python3 on Cardinal next to e3_analysis.py, whose readers it imports:
    python3 -B e3f_analysis.py <report.txt>
Definitions as E1's and E3's: SUMO travel time = duration + departDelay, from the scheduled departure; a SUMO trip is completed when it
arrives normally (arrival >= 0) by 30:00; MATSim's corrected time removes its per-link rounding offset on the route it drove.
Per run: completion, SUMO's mean over its completed trips, the check that SUMO drove the routes it was given (tripinfo routeLength
against each route's length), teleports and route errors in sumo_warnings.log, and the corrected SUMO/MATSim ratio on the trips both
complete: the control (shared routes) against MATSim's single pass (E3 iteration 0), SUMO on MATSim's routes against MATSim's
iteration 100 of the same row and seed. Then the readings fixed in PLAN.md.
"""
import json, re, sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import e3_analysis as e3  # noqa: E402

E3F = e3.HOME / "simforge_e3f_runs"
TIER = "la_50k_car"
E1_SUMO_DIR = e3.HOME / "simforge_rev3_runs/runs/ladder_C2_sumo/la_50k_car/sumo/meso/seed_42"
# (label, config folder, row, seed, routes: "shared" or the MATSim run whose iteration-100 routes SUMO drove)
RUNS = [("control B0 s42", "e3f_B0_sumo_shared", "B0", 42, "shared"), ("control B0 s43", "e3f_B0_sumo_shared", "B0", 43, "shared"),
        ("control C2 s42", "e3f_C2_sumo_shared", "C2", 42, "shared"), ("control C2 s43", "e3f_C2_sumo_shared", "C2", 43, "shared"),
        ("MATSim routes B0 s42", "e3f_B0_sumo_matsim42", "B0", 42, "B0_s42"), ("MATSim routes B0 s43", "e3f_B0_sumo_matsim43", "B0", 43, "B0_s43"),
        ("MATSim routes C2 s42", "e3f_C2_sumo_matsim42", "C2", 42, "C2_s42"), ("MATSim routes C2 s43", "e3f_C2_sumo_matsim43", "C2", 43, "C2_s43")]
ROUTE = re.compile(r'<route id="r_([^"]+)" edges="([^"]*)"')
TELEPORT = re.compile(r"Teleporting vehicle '([^']+)'")


def read_routes(path):
    with open(path, encoding="utf-8") as f:
        return {m.group(1): m.group(2).split() for m in ROUTE.finditer(f.read())}


def read_tripinfo(path):
    rec = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if "<tripinfo " not in line:
                continue
            s = line.strip()
            el = ET.fromstring(s if s.endswith("/>") else s[:-1] + "/>")
            rec[el.get("id")[len("veh_"):]] = (float(el.get("arrival")), float(el.get("duration")) + float(el.get("departDelay")),
                                              float(el.get("routeLength")))
    return rec


def warnings(path):
    tele, errors = 0, {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            if TELEPORT.search(line):
                tele += 1
            elif line.startswith("Error") or "no connection" in line.lower() or "is not known" in line or "has no valid route" in line:
                key = re.sub(r"'[^']*'", "'*'", line.strip())[:120]
                errors[key] = errors.get(key, 0) + 1
    return tele, errors


def main():
    lines = [f"E3 follow-up: SUMO on MATSim's iteration-100 routes at {TIER}, window 30:00", ""]
    static = e3.read_table(e3.E1 / "static" / f"{TIER}.csv.gz")
    trips = sorted(static)
    sched = {t: float(static[t]["sched_dep"]) for t in trips}
    length, fft = e3.read_network(e3.E3 / "e3_C2_matsim_s42" / TIER / "matsim/meso/seed_42" / "network.xml")
    shared = read_routes(E1_SUMO_DIR / "routes.rou.xml")
    import e3_route_checks
    _, banned, only, _ = e3_route_checks.read_bundle(TIER)
    given = {"shared": shared}
    for name in ("B0_s42", "B0_s43", "C2_s42", "C2_s43"):
        given[name] = read_routes(E3F / "inputs" / f"routes_matsim_{name}.rou.xml")
    route_len = {k: {t: sum(length[e] for e in r[t]) for t in trips} for k, r in given.items()}

    def offsets(routes):
        out = {}
        for t in trips:
            ex, ms = e3.ff_times(routes[t], fft)
            out[t] = ms - ex
        return out
    off = {k: offsets(r) for k, r in given.items()}

    matsim = {}
    for row in ("B0", "C2"):
        for seed in (42, 43):
            d = e3.E3 / f"e3_{row}_matsim_s{seed}" / TIER / "matsim/meso" / f"seed_{seed}" / "output/ITERS"
            matsim[(row, seed, 0)] = e3.read_trips(d / "it.0" / "0.trips.csv.gz")
            matsim[(row, seed, 100)] = e3.read_trips(d / "it.100" / "100.trips.csv.gz")

    def done_m(rec, t):
        return t in rec and sched[t] + rec[t][1] <= e3.END

    res = {}
    for label, cfg, row, seed, routes in RUNS:
        base = E3F / "runs" / cfg / TIER
        status = "missing"
        for j in base.glob("benchmark_results_*.json"):
            for r in json.loads(j.read_text()).get("results", []):
                if r.get("seed") == seed:
                    status = r.get("status")
        d = base / "sumo/meso" / f"seed_{seed}"
        lines.append(f"== {label}: {cfg} seed {seed}, routes {routes}, status {status}")
        if status != "success":
            continue
        ti = read_tripinfo(d / "tripinfo.xml")
        tele, errors = warnings(d / "sumo_warnings.log")
        arrived = [t for t in trips if t in ti and ti[t][0] >= 0]
        done_s = [t for t in arrived if sched[t] + ti[t][1] <= e3.END]
        diffs = sorted(ti[t][2] - route_len[routes][t] for t in arrived)
        median = diffs[len(diffs) // 2]
        match = sum(1 for t in arrived if abs(ti[t][2] - route_len[routes][t] - median) <= 1.0) / len(arrived)
        changed = [t for t in arrived if given[routes][t] != shared[t] and abs(route_len[routes][t] - route_len["shared"][t]) > 2.0]
        ch_ok = (sum(1 for t in changed if abs(ti[t][2] - route_len[routes][t] - median) <= 1.0) / len(changed)) if changed else float("nan")
        lines.append(f"  tripinfo records {len(ti)} of {len(trips)}; arrived {len(arrived)}; completed by 30:00 {len(done_s)} "
                     f"({100 * len(done_s) / len(trips):.2f}%); teleports {tele}; route errors {sum(errors.values())} {list(errors.items())[:3]}")
        lines.append(f"  routeLength minus the given route's length: median {median:.2f} m; within 1 m of that for {100 * match:.2f}% of arrived "
                     f"vehicles, and for {100 * ch_ok:.2f}% of the {len(changed)} whose given route's length differs from the shared route's")
        it = 0 if routes == "shared" else 100
        mrec = matsim[(row, seed, it)]
        both = [t for t in done_s if done_m(mrec, t)]
        sm = e3.mean(ti[t][1] for t in both)
        mm = e3.mean(mrec[t][1] for t in both)
        mc = e3.mean(mrec[t][1] - off[routes][t] for t in both)
        r = {"sumo_completion": len(done_s) / len(trips), "sumo_mean_own": e3.mean(ti[t][1] for t in done_s), "matched": len(both),
             "sumo_mean": sm, "matsim_mean": mm, "matsim_mean_corr": mc, "ratio": sm / mm, "ratio_corr": sm / mc, "route_match": match}
        if routes != "shared":
            # trips whose given route uses a move the bundle's turn restrictions ban (e3_route_checks.py's rule, driven links only)
            bad = {t for t in trips if any((a, b) in banned or (a in only and b not in only[a]) for a, b in zip(given[routes][t], given[routes][t][1:]))}
            keep = [t for t in both if t not in bad]
            r["ratio_corr_no_banned"] = e3.mean(ti[t][1] for t in keep) / e3.mean(mrec[t][1] - off[routes][t] for t in keep)
            lines.append(f"  trips whose route uses a banned move {len(bad)}; corrected ratio without them {r['ratio_corr_no_banned']:.4f} "
                         f"(change {r['ratio_corr_no_banned'] - r['ratio_corr']:+.4f})")
        res[label] = r
        lines.append(f"  against MATSim {row} s{seed} iteration {it}: matched {len(both)}, SUMO mean {sm:.1f} s, MATSim mean {mm:.1f} s "
                     f"(corrected {mc:.1f} s), ratio {sm / mm:.4f}, corrected {sm / mc:.4f}; SUMO mean over its own completed trips "
                     f"{r['sumo_mean_own']:.1f} s")
        if routes == "shared":
            e1 = e3.read_table(e3.E1 / "runs" / f"ladder_{row}_sumo__{TIER}__s{seed}.csv.gz")
            e1_done = [t for t in trips if e1[t]["status"] == "1" and sched[t] + float(e1[t]["tt"]) <= e3.END]
            e1_both = [t for t in e1_done if done_m(mrec, t)]
            e1_ratio = e3.mean(float(e1[t]["tt"]) for t in e1_both) / e3.mean(mrec[t][1] - off["shared"][t] for t in e1_both)
            r["e1_ratio_corr"], r["e1_sumo_mean_own"] = e1_ratio, e3.mean(float(e1[t]["tt"]) for t in e1_done)
            same_tt = sum(1 for t in trips if (t in e1_done) == (t in done_s) and (t not in done_s or abs(float(e1[t]["tt"]) - ti[t][1]) < 0.01))  # E1's table rounds to 0.01 s
            lines.append(f"  E1's SUMO run on its own net: completed {len(e1_done)}, mean {r['e1_sumo_mean_own']:.1f} s, corrected ratio "
                         f"{e1_ratio:.4f}; trips with the same completion and travel time as here {same_tt} of {len(trips)}")
        lines.append("")

    lines.append("Readings (PLAN.md); change = corrected ratio on MATSim's routes minus the control's, same row and seed")
    for row in ("C2", "B0"):
        for seed in (42, 43):
            c, m = res.get(f"control {row} s{seed}"), res.get(f"MATSim routes {row} s{seed}")
            if not c or not m:
                lines.append(f"  {row} s{seed}: missing run")
                continue
            ch = m["ratio_corr"] - c["ratio_corr"]
            drop = 1 - m["sumo_mean_own"] / c["sumo_mean_own"]
            verdict = "within 0.02" if abs(ch) <= 0.02 else ("below -0.02" if ch < 0 else "above +0.02")
            lines.append(f"  {row} s{seed}: control {c['ratio_corr']:.4f} (E1 {c['e1_ratio_corr']:.4f}, net effect {c['ratio_corr'] - c['e1_ratio_corr']:+.4f}); "
                         f"on MATSim's routes {m['ratio_corr']:.4f}; change {ch:+.4f} ({verdict}); SUMO's mean {c['sumo_mean_own']:.1f} -> "
                         f"{m['sumo_mean_own']:.1f} s ({100 * drop:.1f}% lower); SUMO completion {100 * c['sumo_completion']:.2f}% -> "
                         f"{100 * m['sumo_completion']:.2f}%")
    Path(sys.argv[1]).write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()

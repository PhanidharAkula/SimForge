#!/usr/bin/env python3
"""E3 (T-ITS revision, 2026-11-28): MATSim with route-choice replanning.

Compares the 8 E3 runs (MATSim B0 and C2, nyc_10k and la_50k, seeds 42 and 43; 100 iterations,
ChangeExpBeta 0.9 and ReRoute 0.1, plan memory 5, innovation off after 80%) with E1's single-pass
MATSim runs and E1's SUMO runs of the same config and seed. Read only. Standard library only; run with
the system python3 on Cardinal:  python3 -B e3_analysis.py <report.txt> <series.csv>
With E3_SMOKE=1 it reads the smoke run instead (chicago_1k B0 seed 42, 2 iterations), to test the script.

Definitions (as E1, analysis/e1_step4/metrics.py):
  travel time  MATSim trav_time from the scheduled departure; SUMO duration + departDelay.
  completed    arrived by 30:00 (scheduled departure + travel time <= 108000 s). A MATSim trip has
               arrived when it is in that iteration's trips file; a SUMO trip when its status is 1.
  ratio        mean SUMO / mean MATSim travel time on the trips both complete. "corr" uses MATSim's
               travel time minus its per-link rounding offset ff_matsim - ff_exact, computed on the
               route MATSim drove in that iteration (E1's formula, matsim_ff_formula.py).
Checks:
  inputs       plans.xml and network.xml identical (md5) to E1's MATSim run of the same config, tier
               and seed; the config.xml lines that differ from E1's are listed.
  iteration 0  every trip's completion and travel time equal E1's single-pass run, and the
               iteration-0 offsets equal E1's static table.
  final        the last iteration's trips file equals output_trips; every agent keeps its start link,
               end link and departure time; one trip per agent.
"""
import csv
import difflib
import gzip
import hashlib
import json
import math
import os
import sys
import xml.etree.ElementTree as ET
from multiprocessing import Pool
from pathlib import Path

HOME = Path.home()
E3 = HOME / "simforge_e3_runs" / "runs"
E1 = HOME / "simforge_rev3_runs" / "e1_step4"
E1M = HOME / "simforge_rev2_runs" / "runs"
END = 108000
CONFIGS = ["B0", "C2"]
TIERS = ["nyc_10k_car", "la_50k_car"]
SEEDS = [42, 43]
# (config, tier, seed, run folder, last iteration)
RUNS = [(c, t, s, f"e3_{c}_matsim_s{s}", 100) for c in CONFIGS for t in TIERS for s in SEEDS]
if os.environ.get("E3_SMOKE"):
    RUNS = [("B0", "chicago_1k_car", 42, "e3_smoke", 2)]


def hms(x):
    h, m, s = x.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def opener(path):
    return gzip.open(path, "rb") if str(path).endswith(".gz") else open(path, "rb")


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else float("nan")


def read_network(path):
    length, fft = {}, {}
    with opener(path) as f:
        for _, el in ET.iterparse(f):
            if el.tag == "link":
                length[el.get("id")] = float(el.get("length"))
                fft[el.get("id")] = float(el.get("length")) / float(el.get("freespeed"))
                el.clear()
    return length, fft


def read_plans(path):
    """trip -> (selected route as a tuple of link ids, departure, plans in memory, distinct routes)."""
    out = {}
    with opener(path) as f:
        for _, el in ET.iterparse(f):
            if el.tag != "person":
                continue
            plans = el.findall("plan")
            sel = [p for p in plans if p.get("selected") == "yes"]
            if not sel and len(plans) == 1:
                sel = plans
            if len(sel) != 1:
                raise SystemExit(f"{path}: {el.get('id')} has {len(sel)} selected plans of {len(plans)}")
            routes = {tuple(p.find("leg/route").text.split()) for p in plans}
            p = sel[0]
            out[el.get("id")[len("person_"):]] = (tuple(p.find("leg/route").text.split()),
                                                  p.find("activity").get("end_time"), len(plans), len(routes))
            el.clear()
    return out


def read_trips(path):
    """trip -> (dep_time, trav_time, wait_time in s, traveled_distance in m); one trip per agent."""
    rec = {}
    with gzip.open(path, "rt") as f:
        for row in csv.DictReader(f, delimiter=";"):
            trip = row["person"][len("person_"):]
            if row["trip_number"] != "1" or trip in rec:
                raise SystemExit(f"{path}: more than one trip for {row['person']}")
            rec[trip] = (hms(row["dep_time"]), hms(row["trav_time"]), hms(row["wait_time"]),
                         float(row["traveled_distance"]))
    return rec


def read_table(path):
    with gzip.open(path, "rt") as f:
        return {r["trip"]: r for r in csv.DictReader(f)}


def read_tsv(path):
    with open(path) as f:
        rows = [r for r in csv.reader(f, delimiter="\t") if r]
    return rows[0], {int(r[0]): [float(x) for x in r[1:]] for r in rows[1:]}


def ff_times(driven, fft):
    """Exact free-flow time and MATSim's free-flow time over the driven links (E1's formula)."""
    exact = sum(fft[e] for e in driven)
    matsim = 1 + sum(math.floor(fft[e]) + 1 for e in driven[:-1]) + math.floor(fft[driven[-1]])
    return exact, matsim


def analyse(run):
    cfg, tier, seed, name, LAST = run
    cut = int(0.8 * LAST)
    d = E3 / name / tier / "matsim" / "meso" / f"seed_{seed}"
    e1d = E1M / f"ladder_{cfg}_matsim" / tier / "matsim" / "meso" / f"seed_{seed}"
    res = {"config": cfg, "tier": tier, "seed": seed, "last": LAST, "status": "missing"}
    notes = []
    for j in sorted((E3 / name / tier).glob("benchmark_results_*.json")):
        for r in json.loads(j.read_text()).get("results", []):
            if r.get("seed") == seed:
                res["status"], res["runtime_s"] = r.get("status"), r.get("runtime_s")
    if res["status"] != "success":
        return res, [], [f"{name} {tier}: run status {res['status']}"], ""

    # Inputs against E1's single-pass run.
    for fn in ("plans.xml", "network.xml"):
        res[f"{fn} same as E1"] = md5(d / fn) == md5(e1d / fn)
        if not res[f"{fn} same as E1"]:
            notes.append(f"{name} {tier}: {fn} differs from E1's")
    a = (e1d / "config.xml").read_text().splitlines()
    b = (d / "config.xml").read_text().splitlines()
    diff = "\n".join(x for x in difflib.unified_diff(a, b, n=0, lineterm="")
                     if not x.startswith(("---", "+++", "@@")))

    static = read_table(E1 / "static" / f"{tier}.csv.gz")
    trips = sorted(static)
    n = len(trips)
    sched = {t: float(static[t]["sched_dep"]) for t in trips}
    e1m = read_table(E1 / "runs" / f"ladder_{cfg}_matsim__{tier}__s{seed}.csv.gz")
    e1s = read_table(E1 / "runs" / f"ladder_{cfg}_sumo__{tier}__s{seed}.csv.gz")
    length, fft = read_network(d / "network.xml")
    p0 = read_plans(d / "plans.xml")
    pN = read_plans(d / "output" / "output_plans.xml.gz")
    t0 = read_trips(d / "output" / "ITERS" / "it.0" / "0.trips.csv.gz")
    tN = read_trips(d / "output" / "ITERS" / f"it.{LAST}" / f"{LAST}.trips.csv.gz")
    tout = read_trips(d / "output" / "output_trips.csv.gz")
    res["trips"] = n
    for label, ids in (("input plans", p0), ("output plans", pN), ("E1 MATSim table", e1m), ("E1 SUMO table", e1s)):
        if set(ids) != set(static):
            notes.append(f"{name} {tier}: {label} trips differ from E1's static table")
    for label, rec in (("it.0", t0), (f"it.{LAST}", tN)):
        extra = set(rec) - set(static)
        if extra:
            notes.append(f"{name} {tier}: {label} has {len(extra)} trips not in E1's static table")
        res[f"{label} dep_time != scheduled"] = sum(1 for t in rec if rec[t][0] != sched.get(t))
    res[f"it.{LAST} trips == output_trips"] = tN == tout
    res["agents with a new start link, end link or departure"] = sum(
        1 for t in trips if pN[t][0][0] != p0[t][0][0] or pN[t][0][-1] != p0[t][0][-1] or pN[t][1] != p0[t][1])

    # Iteration 0 against E1's single-pass run.
    res["it.0 trips differing from E1 single pass"] = sum(
        1 for t in trips
        if (e1m[t]["status"] == "1") != (t in t0) or (t in t0 and float(e1m[t]["tt"]) != t0[t][1]))

    # Free-flow times and rounding offsets on the route driven in each iteration.
    def ff_all(plans):
        off, ffe, rl = {}, {}, {}
        for t in trips:
            driven = plans[t][0][1:]
            ex, ms = ff_times(driven, fft)
            off[t], ffe[t], rl[t] = ms - ex, ex, sum(length[e] for e in driven)
        return off, ffe, rl
    off0, ffe0, rl0 = ff_all(p0)
    offN, ffeN, rlN = ff_all(pN)
    res["it.0 offsets differing from E1 static (> 0.001 s)"] = sum(
        1 for t in trips if abs(off0[t] - (float(static[t]["ff_matsim"]) - float(static[t]["ff_exact"]))) > 1e-3)

    # Routes.
    changed = [t for t in trips if pN[t][0] != p0[t][0]]
    same = [t for t in trips if pN[t][0] == p0[t][0]]
    res["route changed share"] = len(changed) / n
    res["plans per agent (mean)"] = mean(pN[t][2] for t in trips)
    res["agents with more than one distinct route in memory share"] = sum(1 for t in trips if pN[t][3] > 1) / n
    res["changed routes: length change (m, mean)"] = mean(rlN[t] - rl0[t] for t in changed)
    res["changed routes: exact free-flow change (s, mean)"] = mean(ffeN[t] - ffe0[t] for t in changed)

    # MATSim travel time, iteration 0 against the last.
    def done(rec, t):
        return t in rec and sched[t] + rec[t][1] <= END
    for label, rec in (("it.0", t0), (f"it.{LAST}", tN)):
        c = [t for t in trips if done(rec, t)]
        res[f"MATSim completion {label}"] = len(c) / n
        res[f"MATSim mean tt {label} (s)"] = mean(rec[t][1] for t in c)
    res["MATSim mean tt change"] = res[f"MATSim mean tt it.{LAST} (s)"] / res["MATSim mean tt it.0 (s)"] - 1
    # delay against MATSim's own free-flow time (exact free flow + rounding offset) of the route driven in that iteration
    for label, rec, ffe, off in (("it.0", t0, ffe0, off0), (f"it.{LAST}", tN, ffeN, offN)):
        c = [t for t in trips if done(rec, t)]
        res[f"{label}: exact free flow / MATSim free flow / delay of driven routes (s, mean)"] = (
            mean(ffe[t] for t in c), mean(ffe[t] + off[t] for t in c), mean(rec[t][1] - ffe[t] - off[t] for t in c))
    for label, grp in (("changed-route", changed), ("same-route", same)):
        both = [t for t in grp if done(t0, t) and done(tN, t)]
        res[f"{label} trips: MATSim mean tt it.0 / it.{LAST} (s)"] = (
            len(both), mean(t0[t][1] for t in both), mean(tN[t][1] for t in both))

    # SUMO / MATSim ratios, SUMO from E1's run of the same config and seed.
    def sdone(t):
        return e1s[t]["status"] == "1" and sched[t] + float(e1s[t]["tt"]) <= END
    cs = [t for t in trips if sdone(t)]
    ts = {t: float(e1s[t]["tt"]) for t in cs}
    e1rec = {t: (sched[t], float(e1m[t]["tt"])) for t in trips if e1m[t]["status"] == "1"}
    off_e1 = {t: float(static[t]["ff_matsim"]) - float(static[t]["ff_exact"]) for t in trips}
    for label, rec, off in (("E1 single pass", e1rec, off_e1), ("it.0", t0, off0), (f"it.{LAST}", tN, offN)):
        both = [t for t in cs if done(rec, t)]
        sm = mean(ts[t] for t in both)
        res[f"ratio {label}"] = (len(both), sm / mean(rec[t][1] for t in both),
                                 sm / mean(rec[t][1] - off[t] for t in both),
                                 mean(ts[t] for t in cs) / mean(rec[t][1] for t in trips if done(rec, t)))
    for label, grp in (("changed-route", changed), ("same-route", same)):
        both = [t for t in grp if t in ts and done(t0, t) and done(tN, t)]
        sm = mean(ts[t] for t in both)
        res[f"{label} trips: corrected ratio it.0 / it.{LAST}"] = (
            len(both), sm / mean(t0[t][1] - off0[t] for t in both), sm / mean(tN[t][1] - offN[t] for t in both))

    # Scores and travel hours per iteration.
    _, sc = read_tsv(d / "output" / "scorestats.txt")
    _, ph = read_tsv(d / "output" / "ph_modestats.txt")
    res["iterations in scorestats"] = (min(sc), max(sc), len(sc))
    for it in sorted({0, 1, cut, (cut + LAST) // 2, LAST}):
        res[f"avg executed score it.{it}"] = sc[it][0]
    res["score change cut-off -> last"] = (sc[LAST][0] - sc[cut][0]) / abs(sc[cut][0])
    series = [(cfg, tier, seed, it, *sc[it], ph[it][0], ph[it][0] * 3600 / n) for it in sorted(sc)]
    return res, series, notes, diff


def fmt(v):
    if isinstance(v, float):
        return f"{v:.6g}"
    if isinstance(v, tuple):
        return "(" + ", ".join(fmt(x) for x in v) + ")"
    return str(v)


def main():
    report, series_path = Path(sys.argv[1]), Path(sys.argv[2])
    with Pool(len(RUNS)) as pool:
        out = pool.map(analyse, RUNS)
    lines = [f"E3 analysis: {len(RUNS)} runs, window 30:00 ({END} s); innovation cut-off at 80% of the last iteration", ""]
    notes = [x for _, _, ns, _ in out for x in ns]
    lines += ["Check notes: " + (f"{len(notes)}" if notes else "none")] + [f"  {x}" for x in notes] + [""]
    diffs = {}
    for res, _, _, diff in out:
        diffs.setdefault(diff, []).append(f"{res['config']} {res['tier']} s{res['seed']}")
    lines.append("config.xml lines that differ from E1's single-pass run:")
    for diff, runs in diffs.items():
        lines += [f"  runs: {', '.join(runs)}"] + [f"    {x}" for x in diff.splitlines()] + [""]
    for res, _, _, _ in out:
        lines.append(f"== {res['config']} {res['tier']} seed {res['seed']}")
        lines += [f"  {k}: {fmt(v)}" for k, v in res.items() if k not in ("config", "tier", "seed")]
        lines.append("")
    lines.append("Summary (ratio tuples: matched trips, uncorrected, corrected, all-trips)")
    lines.append("config tier seed | score cut-off->last | MATSim tt it.0 -> last | routes changed | "
                 "corrected ratio: E1, it.0, last, change")
    for res, _, _, _ in out:
        if res["status"] != "success":
            lines.append(f"{res['config']} {res['tier']} {res['seed']} | {res['status']}")
            continue
        last = res["last"]
        r_e1, r0, rN = res["ratio E1 single pass"], res["ratio it.0"], res[f"ratio it.{last}"]
        lines.append(f"{res['config']} {res['tier']} {res['seed']} | {100 * res['score change cut-off -> last']:+.3f}% | "
                     f"{res['MATSim mean tt it.0 (s)']:.1f} -> {res[f'MATSim mean tt it.{last} (s)']:.1f} "
                     f"({100 * res['MATSim mean tt change']:+.2f}%) | {100 * res['route changed share']:.1f}% | "
                     f"{r_e1[2]:.4f}, {r0[2]:.4f}, {rN[2]:.4f}, {rN[2] - r0[2]:+.4f}")
    report.write_text("\n".join(lines) + "\n")
    with open(series_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["config", "tier", "seed", "iteration", "score_executed", "score_worst", "score_avg",
                    "score_best", "car_travel_h", "mean_tt_s"])
        for _, series, _, _ in out:
            w.writerows(series)
    print("\n".join(lines[-(len(RUNS) + 2):]))


if __name__ == "__main__":
    main()

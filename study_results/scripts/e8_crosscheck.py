"""Demand robustness (T-ITS revision, E8), analysis step 3: an independent recomputation of sample cells from the raw run outputs.

Standard library only, no E1 code, through the links in analysis/roots (two draw-42 cells among them, whose MATSim runs are the
sweep's and E1's): SUMO from tripinfo.xml and routes.rou.xml, MATSim from output_trips.csv.gz, MATSim's rounding offset
from plans.xml and network.xml with the formula of analysis/matsim_ff_formula.py. Compares completion, matched trips, the corrected
ratio and each engine's mean over its own completed trips with results/per_seed.csv, and the gap on the fixed set (finished in SUMO
B0, C1, C2 and MATSim B0, C2) with results/ladder/ladder_per_seed.csv. Usage: python3 -B e8_crosscheck.py <report.txt>
"""
import csv, gzip, math, sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from e8_common import A, WINDOWS  # noqa: E402

CELLS = [("C2", "sweep_la_r10_050k_g44_car", "30:00"), ("B0", "sweep_nyc_r20_300k_g45_car", "30:00"),
         ("C1", "sweep_chicago_r15_010k_g43_car", "original"), ("C2", "sweep_chicago_r15_300k_g46_car", "original"),
         ("B0", "sweep_la_r10_100k_g46_car", "original"), ("C2", "sweep_nyc_r20_100k_car", "30:00"), ("B0", "la_50k_car", "original")]
PAIRS = {"B0": ("ladder_B0_sumo", "ladder_B0_matsim"), "C1": ("ladder_C1_sumo", "ladder_B0_matsim"), "C2": ("ladder_C2_sumo", "ladder_C2_matsim")}
COMP = {"B0": "B0 baseline", "C1": "C1 speed variation off", "C2": "C2 + same capacity"}
worst = [0.0]


def hms(x):
    h, m, s = x.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def sumo(cfg, scen):
    d = A / "roots/sumo" / cfg / scen / "sumo/meso/seed_42"
    depart = {}
    for _, el in ET.iterparse(d / "routes.rou.xml"):
        if el.tag == "vehicle":
            depart[el.get("id")[len("veh_"):]] = float(el.get("depart"))
            el.clear()
    tt = {}
    with open(d / "tripinfo.xml", encoding="utf-8") as f:
        for line in f:
            if "<tripinfo " in line:
                s = line.strip()
                el = ET.fromstring(s if s.endswith("/>") else s[:-1] + "/>")
                if float(el.get("arrival")) >= 0:
                    tt[el.get("id")[len("veh_"):]] = float(el.get("duration")) + float(el.get("departDelay"))
    return depart, tt


def matsim(cfg, scen):
    d = A / "roots/matsim" / cfg / scen / "matsim/meso/seed_42"
    tt = {}
    with gzip.open(d / "output/output_trips.csv.gz", "rt") as f:
        for r in csv.DictReader(f, delimiter=";"):
            tt[r["person"][len("person_"):]] = hms(r["trav_time"])
    return tt


def offsets(scen):
    d = A / "roots/matsim/ladder_B0_matsim" / scen / "matsim/meso/seed_42"
    fft = {}
    for _, el in ET.iterparse(d / "network.xml"):
        if el.tag == "link":
            fft[el.get("id")] = float(el.get("length")) / float(el.get("freespeed"))
            el.clear()
    off = {}
    for _, el in ET.iterparse(d / "plans.xml"):
        if el.tag == "person":
            driven = el.find("plan/leg/route").text.split()[1:]
            exact = sum(fft[e] for e in driven)
            ms = 1 + sum(math.floor(fft[e]) + 1 for e in driven[:-1]) + math.floor(fft[driven[-1]])
            off[el.get("id")[len("person_"):]] = ms - exact
            el.clear()
    return off


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs)


def compare(lines, label, mine, theirs, tol):
    diff = abs(mine - theirs)
    rel_diff = diff / abs(theirs) if theirs else diff
    worst[0] = max(worst[0], rel_diff)
    lines.append(f"    {label}: recomputed {mine:.6f}, table {theirs:.6f}" + ("" if rel_diff <= tol else "  MISMATCH"))


def main():
    per_seed = list(csv.DictReader(open(A / "results/per_seed.csv")))
    lad = list(csv.DictReader(open(A / "results/ladder/ladder_per_seed.csv")))
    lines = ["E8 independent recomputation of sample cells (raw outputs, standard library only)"]
    for row, scen, window in CELLS:
        end = WINDOWS[window]
        lines.append(f"== {row} {scen} {window}")
        dep, s_tt = sumo(PAIRS[row][0], scen)
        m_tt = matsim(PAIRS[row][1], scen)
        off = offsets(scen)
        trips = sorted(dep)
        cs = {t for t in trips if t in s_tt and dep[t] + s_tt[t] <= end}
        cm = {t for t in trips if t in m_tt and dep[t] + m_tt[t] <= end}
        both = sorted(cs & cm)
        ratio = mean(s_tt[t] for t in both) / mean(m_tt[t] - off[t] for t in both)
        ref = [r for r in per_seed if r["comparison"] == COMP[row] and r["scenario"] == scen and r["window"] == window]
        if len(ref) != 1:
            lines.append(f"    {len(ref)} per_seed rows, expected 1")
            worst[0] = float("inf")
            continue
        ref = ref[0]
        compare(lines, "SUMO completion", len(cs) / len(trips), float(ref["sumo_completion"]), 1e-12)
        compare(lines, "MATSim completion", len(cm) / len(trips), float(ref["matsim_completion"]), 1e-12)
        compare(lines, "matched trips", len(both), float(ref["matched"]), 0)
        compare(lines, "corrected ratio", ratio, float(ref["ratio_corr"]), 1e-9)
        compare(lines, "SUMO mean, own completed", mean(s_tt[t] for t in cs), float(ref["alltrips_sumo_mean"]), 1e-9)
        compare(lines, "MATSim mean, own completed", mean(m_tt[t] for t in cm), float(ref["alltrips_matsim_mean"]), 1e-9)
        # the fixed set of the settings rows
        done = []
        for cfg in ("ladder_B0_sumo", "ladder_C1_sumo", "ladder_C2_sumo"):
            d2, t2 = (dep, s_tt) if cfg == PAIRS[row][0] else sumo(cfg, scen)
            done.append({t for t in trips if t in t2 and d2[t] + t2[t] <= end})
        for cfg in ("ladder_B0_matsim", "ladder_C2_matsim"):
            t2 = m_tt if cfg == PAIRS[row][1] else matsim(cfg, scen)
            done.append({t for t in trips if t in t2 and dep[t] + t2[t] <= end})
        fixed = sorted(set.intersection(*done))
        gap = mean(s_tt[t] for t in fixed) - mean(m_tt[t] - off[t] for t in fixed)
        lref = [r for r in lad if r["set"] == "settings" and r["row"] == row and r["scenario"] == scen and r["window"] == window]
        if len(lref) != 1:
            lines.append(f"    {len(lref)} ladder rows, expected 1")
            worst[0] = float("inf")
            continue
        compare(lines, "fixed-set trips", len(fixed), float(lref[0]["trips_in_set"]), 0)
        compare(lines, "fixed-set gap (s)", gap, float(lref[0]["gap_s"]), 1e-9)
    lines.append(f"largest relative difference: {worst[0]:.3g}")
    Path(sys.argv[1]).write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()

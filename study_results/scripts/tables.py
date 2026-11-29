"""Rebuild the manuscript's data tables from the archived results, and optionally check them against the manuscript.

Table I   (benchmark matrix)  trips and radius from each bundle (demand.csv, config.xml), SCC nodes and links from
                              bundles/bundle_checks_output_2026-10-20.txt
Table III (run time)          runtime_and_compared_trips/e6_e7_2026-11-28.txt, section E7
Table IV  (baseline)          settings_ladder/per_cell.csv, comparison "B0 baseline", window 30:00
Table V   (sensitivity)       settings_ladder/sensitivity.csv, nyc_500k_car, window 30:00
Table II lists the settings and how each is treated; it is text, not data, and is not rebuilt here.

Rounding follows the manuscript: seconds with one decimal below 100 and none above; shares in percent with one
decimal; ratios with three decimals. The two large bundles are read from bundles/<tier>.tar.xz when scenarios/<tier>/
is absent.

Usage (from study_results): python scripts/tables.py [path to the manuscript's main.tex]
With main.tex, every rebuilt row is compared cell by cell with the manuscript's row, and the script exits non-zero
on any difference.
"""
import csv
import re
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parent
TIERS = ["chicago_1k", "nyc_10k", "la_50k", "chicago_200k", "nyc_500k"]


def n0(x):
    # Half up, as the manuscript rounds; Python's round() would take 3158.5 (E7 prints one decimal of 3158.51) to 3158.
    return f"{(-1 if x < 0 else 1) * int(abs(x) + 0.5):,}"


def secs(x):
    return f"{x:.1f}" if x < 100 else n0(x)


def pct(x):
    return f"{100 * x:.1f}%"


def bundle_file(tier, name):
    d = REPO / "scenarios" / f"{tier}_car"
    if (d / name).exists():
        return (d / name).read_text()
    with tarfile.open(HERE / "bundles" / f"{tier}_car.tar.xz") as t:
        return t.extractfile(f"{tier}_car/{name}").read().decode()


def table_i():
    text = (HERE / "bundles" / "bundle_checks_output_2026-10-20.txt").read_text()
    scc = {}
    for block in re.split(r"\n(?===)", text):
        m = re.match(r"== (\w+)_car", block)
        s = re.search(r"SCC ([\d,]+) nodes / ([\d,]+) links", block)
        if m and s:
            scc[m.group(1)] = (s.group(1), s.group(2))
    rows = []
    for t in TIERS:
        trips = bundle_file(t, "demand.csv").count("\n") - 1
        radius = re.search(r"r=([\d.]+)km", bundle_file(t, "config.xml")).group(1)
        rows.append([t, n0(trips), f"{float(radius):g}", *scc[t]])
    return rows


def table_iii():
    text = (HERE / "runtime_and_compared_trips" / "e6_e7_2026-11-28.txt").read_text()
    names = {"sumo": "SUMO meso", "matsim": "MATSim", "dtalite": "DTALite"}
    rows = []
    for m in re.finditer(r"^(\w+)_car, (sumo|matsim|dtalite): \d+ \| ([\d.]+) \(.*?\| [\d.]+ \| [\d.]+ \| ([\d.]+) \| \d+ \| \d+ \| (\d+)$", text, re.M):
        tier, eng, engine_s, e2e, per_thread = m.groups()
        rows.append([tier, names[eng], secs(float(engine_s)), secs(float(e2e)), n0(float(per_thread))])
    return rows


def table_iv():
    rows = []
    with open(HERE / "settings_ladder" / "per_cell.csv", newline="") as f:
        cells = {r["scenario"]: r for r in csv.DictReader(f) if r["comparison"] == "B0 baseline" and r["window"] == "30:00"}
    for t in TIERS:
        r = cells[f"{t}_car"]
        g = lambda k: float(r[k])
        rows.append([t, pct(g("sumo_completion")), pct(g("matsim_completion")), n0(g("matched")), n0(g("matched_sumo_mean")),
                     n0(g("matched_matsim_mean")), f"{g('ratio'):.3f}", f"{g('ratio_corr'):.3f}", f"{g('ratio_alltrips'):.3f}",
                     n0(g("rmse")), pct(g("geh_pct_lt5") / 100 if g("geh_pct_lt5") > 1 else g("geh_pct_lt5")), f"{g('ks'):.3f}"])
    return rows


def table_v():
    order = [("S SUMO teleport 60 s", "SUMO teleport 60 s"), ("S SUMO teleport 900 s", "SUMO teleport 900 s"),
             ("S MATSim stuck time 60 s", "MATSim stuck 60 s"), ("S MATSim stuck time 900 s", "MATSim stuck 900 s"),
             ("S SUMO junction control on", "SUMO junction control on"), ("S MATSim waiting not first", "MATSim waiting not first"),
             ("S SUMO eager insertion", "SUMO eager insertion")]
    with open(HERE / "settings_ladder" / "sensitivity.csv", newline="") as f:
        cells = {r["row"]: r for r in csv.DictReader(f) if r["scenario"] == "nyc_500k_car" and r["window"] == "30:00"}
    rows = []
    for key, label in order:
        r = cells[key]
        c = float(r["change_s"])
        rows.append([label, pct(float(r["sumo_completion"])), pct(float(r["matsim_completion"])), f"{'+' if c > 0 else '-'}{n0(abs(c))}"])
    return rows


def manuscript_rows(tex, label):
    i = tex.index("\\label{" + label + "}")
    body = tex[tex.index("\\midrule", i):tex.index("\\bottomrule", i)]
    out, carry = [], None
    for line in body.split("\\\\"):
        line = line.replace("\\midrule", "").strip()
        if not line:
            continue
        cells = [c.strip() for c in line.split("&")]
        cells = [re.sub(r"\\texttt\{([^}]*)\}", r"\1", c).replace("\\_", "_").replace("{,}", ",").replace("\\%", "%")
                 .replace("$", "").replace("~", " ") for c in cells]
        if cells[0] == "" and carry:  # Table III repeats the tier only on its first row
            cells[0] = carry
        carry = cells[0]
        out.append(cells)
    return out


def main():
    tables = {"tab:matrix": ("Table I", table_i()), "tab:throughput": ("Table III", table_iii()),
              "tab:baseline": ("Table IV", table_iv()), "tab:sens": ("Table V", table_v())}
    tex = Path(sys.argv[1]).read_text() if len(sys.argv) > 1 else None
    bad = 0
    for label, (name, rows) in tables.items():
        print(f"== {name}")
        mine = manuscript_rows(tex, label) if tex else None
        for k, row in enumerate(rows):
            print("   " + " | ".join(row))
            if mine is not None:
                ref = mine[k] if k < len(mine) else []
                if ref != row:
                    bad += 1
                    print(f"   !! manuscript: {' | '.join(ref)}")
        if mine is not None and len(mine) != len(rows):
            bad += 1
            print(f"   !! manuscript has {len(mine)} rows, rebuilt {len(rows)}")
    if tex is not None:
        print(f"compared with {sys.argv[1]}: {'every cell matches' if bad == 0 else f'{bad} rows differ'}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()

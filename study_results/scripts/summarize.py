"""Fixed-network sweep (T-ITS revision, E2): compact tables of the measures, for reading, before any reading is applied.

Plain Python on the fetched results. Usage: python3 summarize.py <results dir> <out.md>
Reads per_cell.csv, per_engine.csv, spread.csv, ladder/decomposition.csv and panel.csv from <results dir>, and the load measure from ../sweep_design (route_checks.csv; load_index2.csv for nyc_500k).
"""
import csv, sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_common import COMPARISON, NETWORKS, trips_of  # noqa: E402

res, out = Path(sys.argv[1]), Path(sys.argv[2])
design = Path(__file__).parent.parent / "sweep_design"
lines = []


def load(p):
    with open(p) as f:
        return list(csv.DictReader(f))


def f(x, fmt="{:.3f}"):
    return "-" if x in ("", None) else fmt.format(float(x))


load_share = {r["scenario"]: float(r["over_capacity_share"]) for r in load(design / "route_checks.csv")}
load_share.update({"nyc_500k_car": float(r["share_vehkm_dc_gt1"]) for r in load(design / "load_index2.csv") if r["tier"] == "nyc_500k_car"})
if (design / "route_checks_nyc10.csv").exists():
    load_share.update({r["scenario"]: float(r["over_capacity_share"]) for r in load(design / "route_checks_nyc10.csv")})
cell = {(r["comparison"], r["scenario"], r["window"]): r for r in load(res / "per_cell.csv")}
engine = {(r["config"], r["scenario"], r["window"]): r for r in load(res / "per_engine.csv")}
spread = {(r["comparison"], r["scenario"], r["window"]): r for r in load(res / "spread.csv")}
dec = {(r["scenario"], r["window"], r["set"], r["row"]): r for r in load(res / "ladder/decomposition.csv")}
panel = defaultdict(list)
for r in load(res / "panel.csv"):
    panel[(r["scenario"], r["window"], r["row"])].append(r)
ROWS = ["B0", "C1", "C2", "C3b", "C3a"]


def ratio(row, scen, win):
    c = cell.get((COMPARISON[row], scen, win))
    if not c or c.get("ratio_corr", "") == "":
        return "-"
    lo, hi = float(c["ratio_corr_min"]), float(c["ratio_corr_max"])
    return f"{float(c['ratio_corr']):.3f}" + ("" if hi - lo < 0.0005 else f" ({lo:.3f}-{hi:.3f})")


for win, label in (("30:00", "30:00"), ("original", "10:00")):
    lines += [f"## Corrected SUMO/MATSim ratio on trips both finished, {label}", "", "Mean over seeds 42-46, seed range in brackets where it is wider than 0.001. SUMO C3a is one run standing for the seeds.", ""]
    for network, levels in NETWORKS.items():
        lines += [f"**{network}**", "", "| Trips | Over capacity | " + " | ".join(ROWS) + " |", "|---|---|" + "---|" * len(ROWS)]
        for s in levels:
            lines.append(f"| {trips_of(s) // 1000}k | {100 * load_share[s]:.1f}% | " + " | ".join(ratio(r, s, win) for r in ROWS) + " |")
        lines.append("")

for win, label in (("30:00", "30:00"), ("original", "10:00")):
    lines += [f"## Share of all trips finished by {label}, SUMO / MATSim", "", "Mean over seeds.", ""]
    for network, levels in NETWORKS.items():
        lines += [f"**{network}**", "", "| Trips | B0 | C2 | C3b | C3a |", "|---|---|---|---|---|"]
        for s in levels:
            cells = []
            for row in ("B0", "C2", "C3b", "C3a"):
                c = cell.get((COMPARISON[row], s, win))
                cells.append("-" if not c or c.get("sumo_completion", "") == "" else f"{100 * float(c['sumo_completion']):.1f} / {100 * float(c['matsim_completion']):.1f}")
            lines.append(f"| {trips_of(s) // 1000}k | " + " | ".join(cells) + " |")
        lines.append("")

lines += ["## Gap on the fixed settings set, 30:00", "", "Trips finished in SUMO B0, C1, C2 and MATSim B0, C2. Gap = mean SUMO minus mean MATSim (corrected), seconds, mean over seeds; share of trips in the set.", ""]
for network, levels in NETWORKS.items():
    lines += [f"**{network}**", "", "| Trips | Set share | B0 gap | C1 gap | C2 gap | C2 ratio |", "|---|---|---|---|---|---|"]
    for s in levels:
        d = {r: dec.get((s, "30:00", "settings", r)) for r in ("B0", "C1", "C2")}
        if not d["B0"]:
            continue
        lines.append(f"| {trips_of(s) // 1000}k | {100 * float(d['B0']['share_of_all']):.1f}% | " + " | ".join(f(d[r]["gap_s"], "{:.1f}") for r in ("B0", "C1", "C2")) + f" | {f(d['C2']['ratio_corr'])} |")
    lines.append("")

lines += ["## One net per network minus each level's own net", "", "Corrected ratio change (mean over seeds, range in brackets), SUMO completion change in points. Levels whose own net is their network's net have no row.", ""]
for win, label in (("30:00", "30:00"), ("original", "10:00")):
    lines += [f"**{label}**", "", "| Level | " + " | ".join(ROWS) + " |", "|---|" + "---|" * len(ROWS)]
    for network, levels in NETWORKS.items():
        for s in levels:
            row_cells = []
            for r in ROWS:
                x = spread.get((COMPARISON[r], s, win))
                if not x:
                    row_cells.append("-")
                    continue
                lo, hi = float(x["ratio_corr_change_min"]), float(x["ratio_corr_change_max"])
                rng = "" if hi - lo < 0.0005 else f" ({lo:+.3f} to {hi:+.3f})"
                row_cells.append(f"{float(x['ratio_corr_change']):+.3f}{rng}, {float(x['completion_pts']):+.2f} pts")
            if any(c != "-" for c in row_cells):
                lines.append(f"| {s} | " + " | ".join(row_cells) + " |")
    lines.append("")

lines += ["## Panel: the 5,000-trip level's trips at every level, 30:00", "", "Corrected ratio on panel trips both engines finished, mean over seeds; SUMO and MATSim mean travel time (s) on those trips.", ""]
for network, levels in NETWORKS.items():
    lines += [f"**{network}**", "", "| Trips | Panel | B0 ratio | B0 SUMO s | B0 MATSim s | C2 ratio | C3a ratio |", "|---|---|---|---|---|---|---|"]
    for s in levels:
        def m(row, k):
            xs = [float(r[k]) for r in panel.get((s, "30:00", row), []) if r[k] != ""]
            return sum(xs) / len(xs) if xs else None
        size = panel.get((s, "30:00", "B0"), [{}])[0].get("panel_trips", "-")
        lines.append(f"| {trips_of(s) // 1000}k | {size} | {f(m('B0', 'ratio_corr'))} | {f(m('B0', 'mean_sumo'), '{:.0f}')} | {f(m('B0', 'mean_matsim_corr'), '{:.0f}')} | {f(m('C2', 'ratio_corr'))} | {f(m('C3a', 'ratio_corr'))} |")
    lines.append("")

out.write_text("\n".join(lines) + "\n")
print(f"wrote {out}")

"""Fixed-network demand sweep figure (T-ITS revision, E2): C2's corrected SUMO/MATSim ratio at 30:00 against load.

One line per network: LA 10 km, Chicago 15 km, NYC 20 km and NYC 10 km. The ratio is the mean over seeds 42-46 on the trips both
engines finished (per_cell.csv from the sweep analysis, which includes NYC at 10 km); the load is the over-capacity share of each
level from its own routes (route_checks.csv, route_checks_nyc10.csv, and load_index2.csv for nyc_500k, whose routes come from E1).
Seed ranges are printed, not drawn: they are smaller than the markers. Colors, markers and line styles come from simforge_style.py
(one color per city across the revision's figures; filled and open markers alternate so overlapping lines stay apart in grayscale).
Reproducible byte for byte through simforge_style.save (bundled fonts, no dates in the files).

Run from the study_results folder: python figures/fig_sweep_ratio.py
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import simforge_style as st  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CELLS = ROOT / "load_sweep/per_cell.csv"
LOADS = [ROOT / "load_sweep/route_checks.csv", ROOT / "load_sweep/route_checks_nyc10.csv"]
NYC500K_LOAD = ROOT / "load_sweep/load_index2.csv"
OUT = ROOT / "figures/fig_sweep_ratio.pdf"

NETWORKS = [  # network key in simforge_style.CITY, scenarios in load order
    ("la", ["sweep_la_r10_005k_car", "sweep_la_r10_010k_car", "sweep_la_r10_025k_car", "la_50k_car", "sweep_la_r10_075k_car",
            "sweep_la_r10_100k_car"]),
    ("chicago", [f"sweep_chicago_r15_{k:03d}k_car" for k in (5, 10, 25, 50, 75, 100, 200, 300)]),
    ("nyc", [f"sweep_nyc_r20_{k:03d}k_car" for k in (5, 10, 25, 50, 75, 100, 200, 300, 400)] + ["nyc_500k_car"]),
    ("nyc10", [f"sweep_nyc_r10_{k:03d}k_car" for k in (5, 10, 25, 50)]),
]
LABELS = {  # scenario: (text, x offset in points, y offset in points, horizontal alignment)
    "sweep_la_r10_100k_car": ("100k", -4, 3, "right"),
    "sweep_chicago_r15_300k_car": ("300k", -5, 3, "right"),
    "sweep_nyc_r20_300k_car": ("300k", -5, 1, "right"),
    "sweep_nyc_r20_400k_car": ("400k", 5, -2, "left"),
    "nyc_500k_car": ("500k", 5, -2, "left"),
}


def ratios():
    out = {}
    with CELLS.open() as f:
        for r in csv.DictReader(f):
            if r["comparison"].startswith("C2") and r["window"] == "30:00":
                out[r["scenario"]] = (float(r["ratio_corr"]), float(r["ratio_corr_min"]), float(r["ratio_corr_max"]),
                                      int(r["seeds"]))
    return out


def loads():
    out = {}
    for p in LOADS:
        with p.open() as f:
            for r in csv.DictReader(f):
                out[r["scenario"]] = 100 * float(r["over_capacity_share"])
    with NYC500K_LOAD.open() as f:
        for r in csv.DictReader(f):
            if r["tier"] == "nyc_500k_car" and r["N"] == "500000":
                out["nyc_500k_car"] = 100 * float(r["share_vehkm_dc_gt1"])
    return out


def main():
    rat, load = ratios(), loads()
    st.setup()
    fig, ax = st.plt.subplots(figsize=(st.COLUMN_WIDTH, 2.35))
    ax.axhline(1.0, color="0.35", linewidth=0.6, zorder=1)
    for city, scenarios in NETWORKS:
        label, color, marker, style, filled = st.CITY[city]
        xs = [load[s] for s in scenarios]
        ys = [rat[s][0] for s in scenarios]
        ax.plot(xs, ys, linestyle=style, marker=marker, color=color, markerfacecolor=color if filled else "white",
                markeredgecolor=color, markeredgewidth=1.0, label=label, zorder=3)
        for s, x, y in zip(scenarios, xs, ys):
            print(f"{s:28s} load {x:5.1f}%  C2 ratio {rat[s][0]:.3f} (seeds {rat[s][3]}, {rat[s][1]:.3f}-{rat[s][2]:.3f})")
            if s in LABELS:
                text, dx, dy, ha = LABELS[s]
                ax.annotate(text, (x, y), textcoords="offset points", xytext=(dx, dy), fontsize=7, ha=ha, color=color)
    ax.set_xlabel("Demanded vehicle-km on over-capacity links (%)")
    ax.set_ylabel("SUMO/MATSim travel-time ratio")
    ax.set_xlim(-2, 100)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.set_ylim(0.85, 2.05)
    ax.legend(loc="upper left", handlelength=2.6)
    fig.tight_layout(pad=0.3)
    st.save(fig, OUT)


if __name__ == "__main__":
    main()

"""Demand robustness figure (T-ITS revision, E8): spread of C2's corrected SUMO/MATSim ratio at 30:00 at each sweep level.

For every E8 level, two bars: the range of the ratio over five demand draws (generator seeds 42-46, engine seed 42, SUMO on one
compiled net per city; colored by city) and over five engine seeds (42-46) on draw 42 (the sweep's own runs; gray). The dashed line
is 0.02, the tolerance fixed before the runs. Data: E8's spread.csv (analysis/e8/results, copied from ~/simforge_e8_runs/analysis).

Run from the study_results folder: python figures/fig_spread_draws.py
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import simforge_style as st  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SPREAD = ROOT / "demand_draws/spread.csv"
OUT = ROOT / "figures/fig_spread_draws.pdf"
LEVELS = [("la", [10, 50, 100]), ("chicago", [10, 50, 100, 300]), ("nyc", [10, 50, 100, 300])]
SHORT = {"la": "Los Angeles", "chicago": "Chicago", "nyc": "New York"}


def main():
    rows = {}
    with SPREAD.open() as f:
        for r in csv.DictReader(f):
            if r["row"] == "C2" and r["window"] == "30:00":
                rows[(r["network"], int(r["level_k"]))] = (float(r["ratio_corr_draws_range"]), float(r["ratio_corr_seeds_range"]))
    st.setup()
    fig, ax = st.plt.subplots(figsize=(st.COLUMN_WIDTH, 1.85))
    x, ticks, labels, groups = 0.0, [], [], []
    width = 0.36
    for city, levels in LEVELS:
        _label, color, _m, _ls, _filled = st.CITY[city]
        start = x
        for k in levels:
            d, s = rows[(city, k)]
            ax.bar(x - width / 2, d, width, color=color, edgecolor="0.15", linewidth=0.4)
            ax.bar(x + width / 2, s, width, color="0.82", edgecolor="0.15", linewidth=0.4, hatch="////")
            ticks.append(x)
            labels.append(f"{k}k")
            print(f"{city:8s} {k:4d}k  draws {d:.3f}  seeds {s:.3f}")
            x += 1.0
        groups.append(((start + x - 1.0) / 2, SHORT[city]))
        x += 0.6
    ax.axhline(0.02, color="0.3", linewidth=0.7, linestyle="--", zorder=3)
    ax.text(x - 0.75, 0.0215, "0.02", fontsize=7, ha="right", va="bottom", color="0.3")
    ax.set_xticks(ticks)
    ax.set_xticklabels(labels)
    ax.tick_params(axis="x", length=0)
    for gx, name in groups:
        ax.text(gx, -0.115, name, ha="center", va="top", fontsize=7.5, transform=ax.get_xaxis_transform())
    ax.set_xlim(-0.7, x - 0.6 + 0.1)
    ax.set_ylim(0, 0.1)
    ax.set_ylabel("Range of the C2 ratio")
    ax.grid(axis="x", visible=False)
    ax.legend(handles=[Patch(facecolor="0.55", edgecolor="0.15", linewidth=0.4, label="Five demand draws (city color)"),
                       Patch(facecolor="0.82", edgecolor="0.15", linewidth=0.4, hatch="////", label="Five engine seeds")],
              loc="upper left", handlelength=1.6)
    fig.tight_layout(pad=0.3)
    fig.subplots_adjust(bottom=0.2)
    st.save(fig, OUT)


if __name__ == "__main__":
    main()

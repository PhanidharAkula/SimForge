"""Settings ladder figure (T-ITS revision, E1), replacing the ladder and stuck-rule tables.

(a) The gap on one fixed set of trips per tier (trips completed by 30:00 in SUMO B0, C1, C2, A2 and MATSim B0, C2), SUMO minus MATSim
mean travel time with MATSim's rounding corrected, as a percentage of MATSim's corrected mean, at B0, C1 and C2; mean over five seeds.
(b) Completion by 30:00 of SUMO and MATSim under C2, C3a (both stuck rules off) and C3b (both at 300 s) at the two tiers where the rule
matters (la_50k completes every trip in every row). Data: E1's ladder decomposition at 30:00 (analysis/e1_step4/results_rev3/ladder/
decomposition.csv, written by E1's ladder.py), sets "settings" for (a) and "all" for (b).

Run from the study_results folder: python figures/fig_ladder.py
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import simforge_style as st  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DEC = ROOT / "settings_ladder/decomposition.csv"
OUT = ROOT / "figures/fig_ladder.pdf"
TIERS = [  # scenario, label, city (color), filled marker and solid line for the large tiers
    ("chicago_1k_car", "chicago_1k", "chicago", "o", False),
    ("nyc_10k_car", "nyc_10k", "nyc", "^", False),
    ("la_50k_car", "la_50k", "la", "D", True),
    ("chicago_200k_car", "chicago_200k", "chicago", "s", True),
    ("nyc_500k_car", "nyc_500k", "nyc", "v", True),
]
STEPS = [("B0", "B0\nbaseline"), ("C1", "C1\nspeed var. off"), ("C2", "C2\nsame capacity")]
STUCK = [("C2", "C2"), ("C3a", "C3a\noff"), ("C3b", "C3b\n300 s")]


def main():
    dec = {}
    with DEC.open() as f:
        for r in csv.DictReader(f):
            if r["window"] == "30:00":
                dec[(r["scenario"], r["set"], r["row"])] = r
    st.setup()
    fig, (ax, bx) = st.plt.subplots(2, 1, figsize=(st.COLUMN_WIDTH, 3.55), gridspec_kw={"height_ratios": [1.25, 1.0]})

    # (a) the ladder on fixed trips
    ax.axhline(0, color="0.35", linewidth=0.6, zorder=1)
    xs = range(len(STEPS))
    for scen, label, city, marker, large in TIERS:
        color = st.CITY[city][1]
        ys = []
        for row, _ in STEPS:
            r = dec[(scen, "settings", row)]
            ys.append(100 * float(r["gap_s"]) / float(r["mean_matsim_corr"]))
        share = float(dec[(scen, "settings", "B0")]["share_of_all"])
        text = label if share > 0.995 else f"{label} ({100 * share:.0f}%)"
        ax.plot(xs, ys, color=color, marker=marker, linestyle="-" if large else "--",
                markerfacecolor=color if large else "white", markeredgecolor=color, markeredgewidth=1.0, label=text, zorder=3)
        print(f"{label:13s} gap % " + "  ".join(f"{y:+.1f}" for y in ys) + f"  (share {share:.3f})")
    ax.set_xticks(list(xs))
    ax.set_xticklabels([t for _, t in STEPS])
    ax.set_xlim(-0.25, len(STEPS) - 0.75)
    ax.set_ylim(-12, 52)
    ax.set_yticks([-10, 0, 10, 20, 30])
    ax.set_ylabel("Gap on fixed trips (%)")
    ax.set_title("(a) Settings ladder", loc="left", fontsize=8)
    ax.legend(loc="upper center", ncol=3, columnspacing=0.9, handlelength=2.2, fontsize=6.5)
    ax.grid(axis="x", visible=False)

    # (b) completion under the stuck rule
    width, x, ticks, labels, groups = 0.36, 0.0, [], [], []
    for scen, label in [("chicago_200k_car", "chicago_200k"), ("nyc_500k_car", "nyc_500k")]:
        start = x
        for row, text in STUCK:
            r = dec[(scen, "all", row)]
            s, m = 100 * float(r["finish_sumo"]), 100 * float(r["finish_matsim"])
            bx.bar(x - width / 2, s, width, color=st.ENGINE["sumo"][1], edgecolor="0.15", linewidth=0.4)
            bx.bar(x + width / 2, m, width, color=st.ENGINE["matsim"][1], edgecolor="0.15", linewidth=0.4, hatch="////")
            ticks.append(x)
            labels.append(text)
            print(f"{label:13s} {row:4s} completed SUMO {s:5.1f}%  MATSim {m:5.1f}%")
            x += 1.0
        groups.append(((start + x - 1.0) / 2, label))
        x += 0.5
    bx.set_xticks(ticks)
    bx.set_xticklabels(labels)
    bx.tick_params(axis="x", length=0)
    for gx, name in groups:
        bx.text(gx, -0.27, name, ha="center", va="top", fontsize=7.5, transform=bx.get_xaxis_transform())
    bx.set_xlim(-0.6, x - 0.5 - 0.4)
    bx.set_ylim(0, 127)
    bx.set_yticks([0, 25, 50, 75, 100])
    bx.set_ylabel("Completed by 30:00 (%)")
    bx.set_title("(b) Stuck-vehicle rule", loc="left", fontsize=8)
    bx.grid(axis="x", visible=False)
    from matplotlib.patches import Patch
    bx.legend(handles=[Patch(facecolor=st.ENGINE["sumo"][1], edgecolor="0.15", linewidth=0.4, label="SUMO"),
                       Patch(facecolor=st.ENGINE["matsim"][1], edgecolor="0.15", linewidth=0.4, hatch="////", label="MATSim")],
              loc="upper center", bbox_to_anchor=(0.5, 1.0), ncol=2, handlelength=1.6)
    fig.tight_layout(pad=0.3, h_pad=0.6)
    fig.subplots_adjust(bottom=0.13)
    st.save(fig, OUT)


if __name__ == "__main__":
    main()

"""Shared look of the revision's Python figures (T-ITS revision).

Colors are the Okabe-Ito colorblind-safe palette; every series also differs by marker and line style, so the figures stay readable
in a grayscale print. Fonts are the STIX fonts bundled with matplotlib (no system font), and save() writes the PDF without dates and
the PNG preview without a software tag, so the same data, script and matplotlib version give byte-identical files.
"""
import hashlib
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

COLUMN_WIDTH = 3.45  # inches, an IEEE column (3.5 in) with a little room
CITY = {  # network: (label, color, marker, line style, filled marker)
    "la": ("Los Angeles, 10 km", "#D55E00", "o", "-", True),
    "chicago": ("Chicago, 15 km", "#0072B2", "s", "--", False),
    "nyc": ("New York, 20 km", "#009E73", "^", "-.", True),
    "nyc10": ("New York, 10 km", "#CC79A7", "D", ":", False),
}
ENGINE = {"sumo": ("SUMO", "#E69F00"), "matsim": ("MATSim", "#56B4E9")}
GRAY = "#8C8C8C"


def setup():
    plt.rcParams.update({
        "font.family": "serif", "font.serif": ["STIXGeneral"], "mathtext.fontset": "stix",
        "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8, "legend.fontsize": 7, "xtick.labelsize": 7, "ytick.labelsize": 7,
        "axes.linewidth": 0.6, "axes.edgecolor": "0.2", "lines.linewidth": 1.2, "lines.markersize": 4.0,
        "axes.grid": True, "grid.color": "0.88", "grid.linewidth": 0.5, "axes.axisbelow": True,
        "xtick.direction": "in", "ytick.direction": "in", "xtick.major.size": 2.5, "ytick.major.size": 2.5,
        "xtick.major.width": 0.6, "ytick.major.width": 0.6, "legend.frameon": False, "pdf.fonttype": 42,
    })


def save(fig, out):
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(out.with_suffix(".png"), dpi=300, metadata={"Software": None})
    for p in (out, out.with_suffix(".png")):
        print(f"wrote {p.name}  md5 {hashlib.md5(p.read_bytes()).hexdigest()}")
    print(f"matplotlib {matplotlib.__version__}")

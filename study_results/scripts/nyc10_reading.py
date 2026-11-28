"""NYC at 10 km (T-ITS revision, E2): apply the reading fixed before its runs (design note, "Added before its runs: NYC at 10 km").

C2's corrected ratio at 30:00, on the trips both engines finished (per_cell.csv, mean over seeds with the seed range), against the over-capacity share. For each NYC 10 km level whose load lies within LA's congested levels (23.2-55.4%) and NYC 20 km's 25k-100k (11.3-64.1%), LA's and NYC 20 km's ratios and seed ranges are interpolated linearly in load between their two neighbouring levels. "About equal": within 0.02, or overlapping seed ranges; a difference within the compiled-network spread at that load (C2: 0.002 at 25k, 0.027 at 50k-100k) is not read as one. "Apart": neither.
Plain Python. Usage: python3 nyc10_reading.py <results dir>
"""
import csv, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_common import NETWORKS, trips_of  # noqa: E402

res = Path(sys.argv[1])
design = Path(__file__).parent.parent / "sweep_design"
load = {}
for name in ("route_checks.csv", "route_checks_nyc10.csv"):
    with open(design / name) as f:
        load.update({r["scenario"]: 100 * float(r["over_capacity_share"]) for r in csv.DictReader(f)})
with open(res / "per_cell.csv") as f:
    cell = {r["scenario"]: r for r in csv.DictReader(f) if r["comparison"] == "C2 + same capacity" and r["window"] == "30:00"}


def curve(network, levels):
    pts = [(load[s], float(cell[s]["ratio_corr"]), float(cell[s]["ratio_corr_min"]), float(cell[s]["ratio_corr_max"])) for s in levels]
    return sorted(pts)


def at(pts, x):
    for (x0, *a), (x1, *b) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            t = (x - x0) / (x1 - x0)
            return tuple(u + t * (v - u) for u, v in zip(a, b))
    return None


def equal(a, b, spread):
    return abs(a[0] - b[0]) <= max(0.02, spread) or (a[1] <= b[2] and b[1] <= a[2])


la = curve("la", [s for s in NETWORKS["la"] if trips_of(s) >= 25000])
nyc20 = curve("nyc", [s for s in NETWORKS["nyc"] if 25000 <= trips_of(s) <= 100000])
print("C2 corrected ratio at 30:00, mean (seed range)")
print(f"{'level':26}{'load %':>8}{'NYC 10 km':>22}{'LA, interpolated':>24}{'NYC 20 km, interpolated':>26}  reading")
verdicts = []
for s in NETWORKS["nyc10"]:
    x = load[s]
    c = cell[s]
    me = (float(c["ratio_corr"]), float(c["ratio_corr_min"]), float(c["ratio_corr_max"]))
    a, b = at(la, x), at(nyc20, x)
    text = f"{s:26}{x:8.1f}{me[0]:10.3f} ({me[1]:.3f}-{me[2]:.3f})"
    if a is None or b is None:
        print(text + f"{'outside the range':>24}{'':>26}  reported, not read")
        continue
    spread = 0.002 if x < 35 else 0.027
    eq_la, eq_ny = equal(me, a, spread), equal(me, b, spread)
    v = "like LA" if eq_la and not eq_ny else "like NYC 20 km" if eq_ny and not eq_la else "between, or like both"
    verdicts.append(v)
    print(text + f"{a[0]:12.3f} ({a[1]:.3f}-{a[2]:.3f}){b[0]:14.3f} ({b[1]:.3f}-{b[2]:.3f})  {v}; differences {me[0] - a[0]:+.3f} and {me[0] - b[0]:+.3f}, threshold {max(0.02, spread):.3f}")
print()
print(f"levels read: {len(verdicts)}; verdicts: {verdicts}")
if verdicts and len(set(verdicts)) == 1:
    print(f"reading: {verdicts[0]} at every level read")
else:
    print("reading: the levels disagree, so neither explains it alone")

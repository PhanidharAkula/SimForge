"""Chicago's reversed gap (T-ITS revision, E2): SUMO's C2 with one queue per segment (--meso-multi-queue false) against the one-network C2 run and MATSim's C2, seed 42.

Plain Python with numpy on the host. Reads ~/simforge_sweep_runs/diag_mq (mq_test.sbatch) and the sweep's per-trip tables. Per level and window (30:00, 10:00): SUMO's completion with per-lane queues (the one-network run) and without; the corrected SUMO/MATSim ratio of each on the trips both it and MATSim finished; SUMO's change on the trips both SUMO runs finished. The control (Chicago 50k with the option at its default) must reproduce the one-network tripinfo byte for byte. Usage: python3 mq_compare.py
"""
import csv, gzip, hashlib, re, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from sweep_common import A, END_10, END_30, W  # noqa: E402

D = W / "diag_mq"
TRIP = re.compile(r'<tripinfo id="veh_([^"]+)".* departDelay="([^"]+)" arrival="([^"]+)".* duration="([^"]+)"')


def body(path):
    h, on = hashlib.md5(), False
    with open(path, "rb") as f:
        for line in f:
            on = on or line.lstrip().startswith(b"<tripinfos")
            if on:
                h.update(line)
    return h.hexdigest()


def table(path, cols):
    with gzip.open(path, "rt") as f:
        rows = list(csv.DictReader(f))
    return [r["trip"] for r in rows], {c: np.array([float(r[c]) if r[c] != "" else np.nan for r in rows]) for c in cols}


ctrl = D / "default/sweep_chicago_r15_050k_car/tripinfo.xml"
orig = W / "one_net/runs/ladder_C2_sumo/sweep_chicago_r15_050k_car/sumo/meso/seed_42/tripinfo.xml"
if ctrl.exists():
    print(f"control, Chicago 50k with the option at its default: tripinfo body {'identical to' if body(ctrl) == body(orig) else 'DIFFERENT FROM'} the one-network run")
print(f"{'level':30}{'window':8}{'SUMO done, per-lane':>20}{'one queue':>10}{'MATSim':>8}{'ratio, per-lane':>16}{'one queue':>10}{'SUMO change on both':>20}")
for p in sorted((D / "nomq").glob("*/stats.xml")):
    scen = p.parent.name
    stats = p.read_text()
    if 'meso-multi-queue value="false"' not in stats:
        print(f"{scen}: option not in stats.xml")
        continue
    trips, st = table(A / "tables/static" / f"{scen}.csv.gz", ["sched_dep", "ff_exact", "ff_matsim"])
    idx = {t: i for i, t in enumerate(trips)}
    _, sd = table(A / "tables/runs" / f"ladder_C2_sumo__{scen}__s42.csv.gz", ["status", "tt"])
    _, md = table(A / "tables/runs" / f"ladder_C2_matsim__{scen}__s42.csv.gz", ["status", "tt"])
    nq = np.full(len(trips), np.nan)
    with open(p.parent / "tripinfo.xml") as f:
        for line in f:
            m = TRIP.search(line)
            if m and float(m.group(3)) >= 0:
                nq[idx[m.group(1)]] = round(float(m.group(4)) + float(m.group(2)), 2)
    mc = md["tt"] - (st["ff_matsim"] - st["ff_exact"])
    for wname, end in (("30:00", END_30), ("10:00", END_10)):
        d_on = (sd["status"] == 1) & (st["sched_dep"] + sd["tt"] <= end)
        d_off = ~np.isnan(nq) & (st["sched_dep"] + nq <= end)
        d_m = (md["status"] == 1) & (st["sched_dep"] + md["tt"] <= end)
        r_on = sd["tt"][d_on & d_m].mean() / mc[d_on & d_m].mean()
        r_off = nq[d_off & d_m].mean() / mc[d_off & d_m].mean()
        both = d_on & d_off
        change = 100 * (nq[both].mean() / sd["tt"][both].mean() - 1)
        print(f"{scen:30}{wname:8}{100 * d_on.mean():19.1f}%{100 * d_off.mean():9.1f}%{100 * d_m.mean():7.1f}%{r_on:16.3f}{r_off:10.3f}{change:19.1f}%")

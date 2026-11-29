"""Saturated single-road test (manuscript Section V-F). Measure SUMO 1.26.0 mesoscopic throughput on a straight corridor with demand far above capacity,
using the SimForge car type and SUMO defaults otherwise (as in the published runs).

Corridor: three 1,000 m edges in a row (so each edge has several 98 m segments), same speed and
lane count. A flow of 3,000 veh/h per lane is inserted on the first edge for 2 h; the sustained
throughput is the number of arrivals at the end of the corridor between t = 3,600 and 7,200 s.
Compared with the source formula (MESegment.h tauWithVehLength): gross headway per lane =
tau + (length + minGap) / speed limit, with tau = meso-tauff 1.13 s (free to free) or
meso-taujf 1.73 s (jammed to free), vehicle tau 1.0. The MATSim column is its nominal flow capacity
(1,800 veh/h per lane at the baseline), not a measurement.

Usage (repository root, with the venv active): python study_results/capacity_test/meso_capacity_test.py [work dir]
"""
import re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "work"; HERE.mkdir(exist_ok=True)
SUMO_BIN = Path(shutil.which("sumo")).parent  # SUMO 1.26.0 (the venv's eclipse-sumo, as in the pinned image)
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # repository root, for adapters.common
from adapters.common.vehicle_types import sumo_vtype_xml, CAR_LENGTH_M, CAR_MIN_GAP_M

L = CAR_LENGTH_M + CAR_MIN_GAP_M
print(f"vType used: {sumo_vtype_xml().strip()}")
print(f"{'speed m/s':>9} {'lanes':>5} {'speeddev':>8} | {'measured veh/h/lane':>19} | {'formula ff':>10} {'formula jf':>10} | MATSim")
for speed in (8.33, 13.89, 22.22):
    for lanes in (1, 2, 3):
        for speeddev in ("0", "-1"):
            d = HERE / f"v{speed}_l{lanes}_sd{speeddev}"
            d.mkdir(exist_ok=True)
            (d / "n.nod.xml").write_text('<nodes>' + "".join(f'<node id="n{i}" x="{1000*i}" y="0" type="priority"/>' for i in range(4)) + '</nodes>')
            (d / "e.edg.xml").write_text('<edges>' + "".join(f'<edge id="e{i}" from="n{i}" to="n{i+1}" numLanes="{lanes}" speed="{speed}" length="1000.00"/>' for i in range(3)) + '</edges>')
            subprocess.run([str(SUMO_BIN / "netconvert"), "--node-files", "n.nod.xml", "--edge-files", "e.edg.xml",
                            "--output-file", "net.net.xml", "--no-turnarounds"], cwd=d, check=True, capture_output=True)
            (d / "r.rou.xml").write_text(f'<routes>\n{sumo_vtype_xml()}\n  <route id="r" edges="e0 e1 e2"/>\n'
                                         f'  <flow id="f" type="simforge_car" route="r" begin="0" end="7200" vehsPerHour="{3000*lanes}" departLane="best"/>\n</routes>')
            subprocess.run([str(SUMO_BIN / "sumo"), "-n", "net.net.xml", "-r", "r.rou.xml", "--mesosim",
                            "--begin", "0", "--end", "7200", "--seed", "42", "--default.speeddev", speeddev,
                            "--tripinfo-output", "tripinfo.xml", "--no-step-log", "--no-warnings"],
                           cwd=d, check=True, capture_output=True)
            arr = [float(x) for x in re.findall(r'arrival="([0-9.]+)"', (d / "tripinfo.xml").read_text())]
            q = sum(1 for a in arr if 3600 <= a < 7200) / lanes
            ff = 3600 / (1.13 + L / speed); jf = 3600 / (1.73 + L / speed)
            print(f"{speed:9.2f} {lanes:5d} {speeddev:>8} | {q:19.0f} | {ff:10.0f} {jf:10.0f} | 1800")

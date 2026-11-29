"""Saturated discharge test of SUMO and MATSim at the ladder's baseline (B0) and capacity-matched (C2) settings.

Writes nine corridor scenario bundles and four runspecs. Each corridor is three 1,000 m links in a row (n0 -> n1 -> n2
-> n3, with the reverse links so that the network is strongly connected), at one speed limit (8.33, 13.89 or
22.22 m/s) and one lane count (1, 2 or 3). Every trip goes from n0 to n3, and trips depart at 3,000 veh/h per lane
for two hours, above every capacity tested, so a queue forms at the entry and the corridor discharges at its
capacity. The runspecs repeat the published ladder runspecs' engine options exactly (ladder_B0_sumo, ladder_C2_sumo,
ladder_B0_matsim, ladder_C2_matsim), with the end time set to the corridor's 7,200 s and one seed.

Usage: python make_inputs.py <out dir>   (writes <out dir>/scenarios/<id>/ and <out dir>/runspecs/*.yaml)
"""
import hashlib
import math
import sys
from pathlib import Path

SPEEDS = (8.33, 13.89, 22.22)
LANES = (1, 2, 3)
LENGTH_M = 1000.0
DEMAND_PER_LANE_H = 3000
END_S = 7200
LAT0, LON0 = 41.88, -87.65  # any place works; lengths are given explicitly
CONFIGS = {
    "discharge_B0_sumo": ("sumo", "{end_time_s: %d}" % END_S),
    "discharge_C2_sumo": ("sumo", '{end_time_s: %d, sumo_args: ["--default.speeddev", "0", "--meso-tauff", "1.73", "--meso-taufj", "1.73"]}' % END_S),
    "discharge_B0_matsim": ("matsim", "{end_time_s: %d}" % END_S),
    "discharge_C2_matsim": ("matsim", "{end_time_s: %d, link_capacity_tau_s: 1.73}" % END_S),
}


def scenario_id(speed, lanes):
    return f"corridor_v{round(speed * 100):04d}_l{lanes}"


def write_bundle(d: Path, sid: str, speed: float, lanes: int):
    d.mkdir(parents=True, exist_ok=True)
    dlon = LENGTH_M / (111320.0 * math.cos(math.radians(LAT0)))
    nodes = "\n".join(f'    <node id="n{i}" x="{LON0 + i * dlon:.7f}" y="{LAT0:.7f}" type="intersection"/>' for i in range(4))
    links = []
    for i in range(3):
        for lid, a, b in ((f"l{i}", i, i + 1), (f"r{i}", i + 1, i)):
            links.append(f'    <link id="{lid}" from="n{a}" to="n{b}" length="{LENGTH_M:.2f}" lanes="{lanes}" '
                         f'speed_limit="{speed}" highway_type="primary"/>')
    (d / "network.xml").write_text(
        "<?xml version='1.0' encoding='UTF-8'?>\n<network>\n"
        '  <metadata crs="EPSG:4326" units_length="meters" units_speed="m/s" source="synthetic"/>\n'
        f"  <nodes>\n{nodes}\n  </nodes>\n  <links>\n" + "\n".join(links) + "\n  </links>\n</network>\n")
    n = DEMAND_PER_LANE_H * lanes * END_S // 3600
    rows = ["trip_id,origin_node_id,destination_node_id,departure_time_s,mode,dest_source,purpose"]
    rows += [f"t{i},n0,n3,{i * 3600 // (DEMAND_PER_LANE_H * lanes)},car,synthetic,discharge_test" for i in range(n)]
    (d / "demand.csv").write_text("\n".join(rows) + "\n")
    (d / "config.xml").write_text(
        "<?xml version='1.0' encoding='UTF-8'?>\n<config>\n"
        f'  <metadata scenario_id="{sid}" created_by="discharge_test">\n'
        f"    <description>Corridor of three {LENGTH_M:.0f} m links, {lanes} lane(s), {speed} m/s, "
        f"{DEMAND_PER_LANE_H} veh/h per lane for {END_S // 3600} h</description>\n  </metadata>\n"
        f'  <time start_time_s="0" end_time_s="{END_S}" time_step_s="1"/>\n'
        '  <random seed="42" engine_seed_mode="fixed"/>\n'
        '  <units length="meters" speed="m/s" time="seconds"/>\n'
        '  <simulation warmup_time_s="0" aggregation_interval_s="300"/>\n</config>\n')
    (d / "signals.xml").write_text("<?xml version='1.0' encoding='UTF-8'?>\n<signals>\n</signals>\n")
    files = [("network", "network.xml"), ("demand", "demand.csv"), ("config", "config.xml"), ("signals", "signals.xml")]
    entries = "\n".join(f'    <file type="{t}" path="{p}" sha256="{hashlib.sha256((d / p).read_bytes()).hexdigest()}"/>' for t, p in files)
    (d / "manifest.xml").write_text(
        "<?xml version='1.0' encoding='UTF-8'?>\n<manifest version=\"0.2\">\n"
        f'  <scenario id="{sid}"/>\n  <canonical_files>\n{entries}\n  </canonical_files>\n</manifest>\n')


def main():
    out = Path(sys.argv[1])
    sids = []
    for speed in SPEEDS:
        for lanes in LANES:
            sid = scenario_id(speed, lanes)
            write_bundle(out / "scenarios" / sid, sid, speed, lanes)
            sids.append(sid)
    (out / "runspecs").mkdir(parents=True, exist_ok=True)
    for name, (engine, opts) in CONFIGS.items():
        runs = "".join(
            f"  - {{scenario_id: {sid}, scenario_path: scenarios/{sid},\n"
            f"     engine: {engine}, mode: mesoscopic, repeats: 1, seed: 42, seed_increment: true, timeout_s: 1800,\n"
            f"     engine_options: {opts}}}\n" for sid in sids)
        (out / "runspecs" / f"{name}.yaml").write_text(
            f"name: {name}\ndescription: Saturated discharge test on corridors, {name.split('_')[1]} settings as in "
            f"ladder_{name.split('_', 1)[1]}; end 02:00; seed 42.\noutput_dir: runs/{name}\nruns:\n{runs}")
    print(f"{len(sids)} bundles and {len(CONFIGS)} runspecs in {out}")


if __name__ == "__main__":
    main()

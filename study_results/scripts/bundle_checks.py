"""Checks on regenerated bundles (T-ITS revision, 2026-10-20).

Usage: python bundle_checks.py <new root> [<second-run root>] (run from the repo root)

For every bundle in <new root>: validator verdict; road types (none of the OSMnx "drive" exclusions
may appear; types without a default speed are listed); node, link, SCC, signal and turn-restriction
counts; trips requested vs generated; feasible share; trip purposes; and the same numbers for the
v1 bundle in scenarios/ for comparison. With a second-run root, every canonical file must be
byte-identical between the two generations.
"""
import csv, hashlib, io, json, re, sys
from collections import Counter
from contextlib import redirect_stdout
from pathlib import Path

DRIVE_EXCLUDED = re.compile(
    "abandoned|bridleway|bus_guideway|construction|corridor|cycleway|elevator|escalator|footway|no|path|"
    "pedestrian|planned|platform|proposed|raceway|razed|rest_area|service|services|steps|track")
FILES = ["network.xml", "demand.csv", "config.xml", "signals.xml", "manifest.xml"]


def describe(b: Path) -> dict:
    sys.path.insert(0, ".")
    from adapters.common.feasibility import feasible_trip_ids
    from pipeline.network.build_network_from_osm import DEFAULT_SPEEDS_MPS
    from pipeline.validation.validate_bundle import validate_bundle
    with redirect_stdout(io.StringIO()):
        valid = validate_bundle(b)
    net = (b / "network.xml").read_text()
    types = Counter(re.findall(r'<link [^>]*highway_type="([^"]*)"', net))
    feasible, rep = feasible_trip_ids(b / "network.xml", b / "demand.csv", supported_modes={"car"})
    with (b / "demand.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    meta = json.loads((b / "generation_metadata.json").read_text()) if (b / "generation_metadata.json").exists() else {}
    return {
        "valid": valid,
        "nodes": rep.total_nodes, "links": rep.total_links, "scc_nodes": rep.scc_nodes, "scc_links": rep.scc_links,
        "signal_nodes": net.count('has_signal="true"'),
        "turn_restrictions": net.count("<turn_restriction "),
        "trips_requested": meta.get("trips_requested"), "trips": len(rows), "feasible": len(feasible),
        "non_car_types": {t: c for t, c in types.items() if DRIVE_EXCLUDED.search(t)},
        "no_default_speed": {t: c for t, c in types.items() if t not in DEFAULT_SPEEDS_MPS},
        "types": dict(types.most_common()),
        "purposes": dict(Counter(r.get("purpose", "") for r in rows).most_common()),
        "generation_time_s": meta.get("generation_time_s"),
    }


def main():
    new_root = Path(sys.argv[1])
    second = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    for b in sorted(p for p in new_root.iterdir() if (p / "manifest.xml").exists()):
        d = describe(b)
        v1 = describe(Path("scenarios") / b.name) if (Path("scenarios") / b.name / "manifest.xml").exists() else None
        print(f"== {b.name}: validator {'VALID' if d['valid'] else 'INVALID'}; generated in {d['generation_time_s']} s")
        print(f"   nodes {d['nodes']:,}, links {d['links']:,}, SCC {d['scc_nodes']:,} nodes / {d['scc_links']:,} links; "
              f"signal nodes {d['signal_nodes']:,}; turn restrictions {d['turn_restrictions']:,}")
        if v1:
            print(f"   v1 bundle: nodes {v1['nodes']:,}, links {v1['links']:,}, SCC {v1['scc_nodes']:,} / {v1['scc_links']:,}, "
                  f"signal nodes {v1['signal_nodes']:,}, turn restrictions {v1['turn_restrictions']:,}")
        print(f"   trips requested {d['trips_requested']}, generated {d['trips']:,}, feasible {d['feasible']:,} "
              f"({100 * d['feasible'] / d['trips']:.2f}%)" + (f"; v1 feasible {v1['feasible']:,}" if v1 else ""))
        print(f"   non-car road types: {d['non_car_types'] or 'none'}; types without a default speed: {d['no_default_speed'] or 'none'}")
        print(f"   road types: {d['types']}")
        print(f"   purposes: {d['purposes']}" + (f"\n   v1 purposes: {v1['purposes']}" if v1 else ""))
        if second and (second / b.name).exists():
            same = {f: hashlib.md5((b / f).read_bytes()).hexdigest() == hashlib.md5((second / b.name / f).read_bytes()).hexdigest()
                    for f in FILES}
            print(f"   second generation byte-identical: {same}")


if __name__ == "__main__":
    main()

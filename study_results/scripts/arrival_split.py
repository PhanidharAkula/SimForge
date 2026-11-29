"""SUMO arrivals split into ordinary, teleport-assisted, and not completed (manuscript Sections V-E and V-F).

Reads settings_ladder/per_cell.csv (window 30:00) and writes settings_ladder/arrival_split.csv: for every SUMO
configuration and tier, the share of all trips that arrived by 30:00 without a teleport, after at least one teleport,
or not at all (no arrival, or a teleport that carried the vehicle past its last edge), each a mean over the seeds;
MATSim's completion is copied from the same row for comparison. A SUMO configuration that appears in several
comparisons has the same completion in each, and is written once.

MATSim's stuck rule (removeStuckVehicles false, stuckTime 10 s at the baseline) moves the front vehicle on without an
event of its own, so its arrivals cannot be split this way: matsim_event_types_chicago_200k_B0_s42.txt lists every
event type in one baseline run, where the only abort events are the trips still en route at the end time.

Usage (from study_results): python scripts/arrival_split.py
"""
import csv
from pathlib import Path

TRIPS = {"chicago_1k_car": 1000, "nyc_10k_car": 10000, "la_50k_car": 50000, "chicago_200k_car": 200000, "nyc_500k_car": 500000}


def main():
    here = Path(__file__).resolve().parents[1] / "settings_ladder"
    out, seen = [], set()
    with open(here / "per_cell.csv", newline="") as f:
        for r in csv.DictReader(f):
            key = (r["sumo_config"], r["scenario"])
            if r["window"] != "30:00" or key in seen:
                continue
            seen.add(key)
            if not r["sumo_completion"]:
                continue  # no five-seed cell (nyc_500k with the stuck rule off; reported from the cut runs)
            n = TRIPS[r["scenario"]]
            done = float(r["sumo_completion"])
            tele = float(r["sumo_completed_teleported"]) / n
            out.append({"sumo_config": r["sumo_config"], "scenario": r["scenario"], "seeds": r["seeds"],
                        "sumo_ordinary": round(done - tele, 5), "sumo_after_teleport": round(tele, 5),
                        "sumo_not_completed": round(1 - done, 5), "matsim_completion": round(float(r["matsim_completion"]), 5)})
    with open(here / "arrival_split.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    for r in out:
        print(f"{r['sumo_config']:20s} {r['scenario']:17s} ordinary {100 * r['sumo_ordinary']:5.1f}%  after a teleport "
              f"{100 * r['sumo_after_teleport']:5.1f}%  not completed {100 * r['sumo_not_completed']:5.1f}%  "
              f"(MATSim completed {100 * r['matsim_completion']:5.1f}%)")


if __name__ == "__main__":
    main()

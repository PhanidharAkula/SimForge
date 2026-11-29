"""Demand composition of the five tiers (manuscript Section III-C): trip purposes, school chains, departures.

The demand generator (pipeline/demand/generate_census_demand.py) gives a schedule-driven commuter a school chain when
another member of the household is under 18 (any age from 0 to 17) and a school building (OSM kind school,
kindergarten, preschool, college or university) lies within 5 km of home: the commute becomes home -> nearest school
(HBSchool_AM) plus school -> work (HBW_AM_chained), and in the evening work -> school (HBW_PM_chained) plus
school -> home (HBSchool_PM). Every trip is its own agent, and both legs of a chain get the same departure time.
Gravity-destination trips never get a school leg.

This script counts, per tier: trips by purpose; the share of trips in school chains; commuters (a direct HBW trip or
one chain each) and the share of them who stop at a school; whether every school leg has its partner leg from the
same school node at the same second; and the share of departures on whole minutes. It also prints a checksum of the
sorted (trip id, departure) pairs, equal to the one computed from the runs' per-trip tables.

Usage (repository root): python study_results/scripts/demand_composition.py
"""
import collections
import csv
import hashlib
from pathlib import Path

TIERS = ["chicago_1k", "nyc_10k", "la_50k", "chicago_200k", "nyc_500k"]


def main():
    root = Path(__file__).resolve().parents[2]
    for tier in TIERS:
        path = root / "scenarios" / f"{tier}_car" / "demand.csv"
        with open(path, newline="") as f:
            rows = list(csv.DictReader(f))
        n = len(rows)
        purposes = collections.Counter(r["purpose"] for r in rows)
        sources = collections.Counter(r["dest_source"] for r in rows)
        chain_trips = sum(v for k, v in purposes.items() if k.startswith("HBSchool") or k.endswith("_chained"))
        chains = sum(v for k, v in purposes.items() if k.startswith("HBSchool"))
        direct = sum(v for k, v in purposes.items() if k in ("HBW_AM", "HBW_PM"))
        commuters = direct + chains

        def paired(school_purpose, partner_purpose, school_key, partner_key):
            partners = collections.Counter((r[partner_key], r["departure_time_s"]) for r in rows if r["purpose"] == partner_purpose)
            legs = [r for r in rows if r["purpose"] == school_purpose]
            hit = 0
            for r in legs:
                k = (r[school_key], r["departure_time_s"])
                if partners[k] > 0:
                    partners[k] -= 1
                    hit += 1
            return len(legs), hit

        am = paired("HBSchool_AM", "HBW_AM_chained", "destination_node_id", "origin_node_id")
        pm = paired("HBSchool_PM", "HBW_PM_chained", "origin_node_id", "destination_node_id")
        whole_min = sum(1 for r in rows if float(r["departure_time_s"]) % 60 == 0)
        pairs = sorted((r["trip_id"], int(float(r["departure_time_s"]))) for r in rows)
        digest = hashlib.md5("".join(f"{a},{b}\n" for a, b in pairs).encode()).hexdigest()
        print(f"== {tier}: {n} trips")
        print(f"   destination source: {dict(sorted(sources.items()))}")
        print(f"   purposes: {dict(sorted(purposes.items()))}")
        print(f"   trips in school chains: {chain_trips} ({100 * chain_trips / n:.2f}%)")
        print(f"   commuters (direct work trips plus chains): {commuters}; stopping at a school: {chains} ({100 * chains / max(1, commuters):.1f}%)")
        print(f"   morning school legs {am[0]}, with a school -> work leg from the same school at the same second: {am[1]}")
        print(f"   evening school legs {pm[0]}, with a work -> school leg to the same school at the same second: {pm[1]}")
        print(f"   departures on whole minutes: {100 * whole_min / n:.1f}%")
        print(f"   md5 of sorted (trip id, departure s): {digest}")


if __name__ == "__main__":
    main()

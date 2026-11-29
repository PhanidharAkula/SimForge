"""SUMO --statistic-output and --error-log parsing (vehicle and teleport counts)."""

from __future__ import annotations

from pathlib import Path

from adapters.sumo.sumo_adapter import (
    parse_sumo_output,
    parse_sumo_statistics,
    parse_sumo_teleports,
)

# Message forms SUMO 1.26.0 writes (meso single and multi-step jumps, the
# jump past the route end, and the microsim form), plus unrelated lines.
WARNINGS_LOG = """\
Warning: Teleporting vehicle 'veh_t1'; waited too long, from edge 'l1':0 to edge 'l2':1, time=25800.00.
Warning: Teleporting vehicle 'veh_t2'; waited too long, from edge 'l7':0, time=26000.00.
Warning: Vehicle 'veh_t2' teleports beyond arrival edge 'l7', time=26004.21.
Warning: Teleporting vehicle 'veh_t1'; waited too long, from edge 'l9':2, time=27000.00.
Warning: Teleporting vehicle 'veh_t3'; waited too long (jam), lane='l4_0', time=26500.00.
Warning: Vehicle 'veh_t1' ends teleporting on edge 'l10':0, time=27003.00.
Warning: Ambiguity in turnarounds computation at junction 'n10033'.
"""


def test_parse_sumo_teleports(tmp_path: Path):
    p = tmp_path / "sumo_warnings.log"
    p.write_text(WARNINGS_LOG)
    assert parse_sumo_teleports(p) == {"veh_t1": 2, "veh_t2": 1, "veh_t3": 1}


def test_vehicle_seen_only_beyond_arrival_edge_is_still_flagged(tmp_path: Path):
    p = tmp_path / "sumo_warnings.log"
    p.write_text("Warning: Vehicle 'veh_t9' teleports beyond arrival edge 'l1', time=1.00.\n")
    assert parse_sumo_teleports(p) == {"veh_t9": 0}

# Trimmed from a real SUMO 1.26.0 meso run of chicago_1k_car seed 42.
STATS_XML = """<?xml version="1.0" encoding="UTF-8"?>
<statistics xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/statistic_file.xsd">
    <vehicles loaded="1000" inserted="1000" running="206" waiting="0"/>
    <teleports total="20" jam="20" yield="0" wrongLane="0"/>
    <vehicleTripStatistics count="794" routeLength="3259.31" speed="13.57" duration="268.93"/>
</statistics>
"""


def test_parse_sumo_statistics(tmp_path: Path):
    p = tmp_path / "stats.xml"
    p.write_text(STATS_XML)
    assert parse_sumo_statistics(p) == {
        "vehicles": {"loaded": 1000, "inserted": 1000, "running": 206, "waiting": 0},
        "teleports": {"total": 20, "jam": 20, "yield": 0, "wrongLane": 0},
    }


def test_parse_sumo_output_includes_statistics_when_present(tmp_path: Path):
    (tmp_path / "stats.xml").write_text(STATS_XML)
    metrics = parse_sumo_output(tmp_path)
    assert metrics["sumo_statistics"]["teleports"]["total"] == 20
    assert "travel_time" not in metrics  # no tripinfo.xml in this folder


def test_parse_sumo_output_without_statistics(tmp_path: Path):
    assert "sumo_statistics" not in parse_sumo_output(tmp_path)

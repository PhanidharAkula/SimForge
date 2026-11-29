"""The PBF slicer's network-type filter (pipeline/network/load_network_from_pbf.py).

"drive" and "drive_service" mirror OSMnx 2.0.7's filters of the same name, evaluated like Overpass
(unanchored regex, absent key passes); "all" keeps every highway way, as the v1 bundles did.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from pipeline.network.build_network_from_osm import BoundingBox
from pipeline.network.load_network_from_pbf import (
    NETWORK_FILTERS,
    _slice_pbf_to_xml,
    way_passes_network_filter,
)

DRIVE_DROPPED = ["footway", "pedestrian", "cycleway", "steps", "path", "corridor", "elevator",
                 "escalator", "bridleway", "platform", "track", "construction", "proposed",
                 "service", "services", "rest_area", "raceway", "bus_guideway", "abandoned"]
DRIVE_KEPT = ["motorway", "motorway_link", "trunk", "primary", "secondary", "tertiary",
              "tertiary_link", "unclassified", "residential", "living_street", "road", "busway"]


class TestDriveRule:
    @pytest.mark.parametrize("highway", DRIVE_DROPPED)
    def test_non_car_highway_types_are_dropped(self, highway):
        assert not way_passes_network_filter({"highway": highway}, "drive")

    @pytest.mark.parametrize("highway", DRIVE_KEPT)
    def test_car_roads_are_kept(self, highway):
        assert way_passes_network_filter({"highway": highway}, "drive")

    @pytest.mark.parametrize("tags", [
        {"highway": "residential", "access": "private"},
        {"highway": "residential", "area": "yes"},
        {"highway": "residential", "motor_vehicle": "no"},
        {"highway": "residential", "motorcar": "no"},
        {"highway": "residential", "service": "driveway"},
        {"highway": "residential", "service": "parking_aisle"},
    ])
    def test_access_and_area_tags_drop_a_road(self, tags):
        assert not way_passes_network_filter(tags, "drive")

    def test_other_access_values_keep_a_road(self):
        assert way_passes_network_filter({"highway": "residential", "access": "yes"}, "drive")
        assert way_passes_network_filter({"highway": "residential", "access": "destination"}, "drive")

    def test_overpass_style_substring_matching(self):
        # Overpass applies ["highway"!~"...|no|..."] as an unanchored search, as OSMnx relies on.
        assert not way_passes_network_filter({"highway": "unknown"}, "drive")
        assert not way_passes_network_filter({"highway": "residential", "access": "private;customers"}, "drive")


class TestDriveServiceRule:
    def test_general_service_roads_are_kept(self):
        assert way_passes_network_filter({"highway": "service"}, "drive_service")
        assert way_passes_network_filter({"highway": "service", "service": "driveway"}, "drive_service")

    def test_parking_aisles_and_non_car_types_are_dropped(self):
        assert not way_passes_network_filter({"highway": "service", "service": "parking_aisle"}, "drive_service")
        assert not way_passes_network_filter({"highway": "services"}, "drive_service")
        assert not way_passes_network_filter({"highway": "footway"}, "drive_service")


def test_all_keeps_every_highway_way():
    assert NETWORK_FILTERS["all"] == []
    for highway in DRIVE_DROPPED + DRIVE_KEPT:
        assert way_passes_network_filter({"highway": highway, "access": "private"}, "all")


def test_unsupported_network_type_is_rejected(tmp_path: Path):
    with pytest.raises(ValueError, match="not supported"):
        _slice_pbf_to_xml(tmp_path / "in.osm", None, tmp_path / "out.osm", network_type="walk")


def test_slicer_writes_only_drivable_ways(tmp_path: Path):
    """End to end through pyosmium: a residential street, a footway, a private road and a
    service road share the same nodes; "drive" keeps only the street, "all" keeps all four."""
    osmium = pytest.importorskip("osmium")
    src = tmp_path / "in.osm"
    writer = osmium.SimpleWriter(str(src))
    coords = [(41.880, -87.630), (41.881, -87.629), (41.882, -87.628)]
    for i, (lat, lon) in enumerate(coords, start=1):
        writer.add_node(osmium.osm.mutable.Node(id=i, location=(lon, lat), version=1))
    ways = {10: {"highway": "residential"}, 11: {"highway": "footway"},
            12: {"highway": "residential", "access": "private"}, 13: {"highway": "service"}}
    for wid, tags in ways.items():
        writer.add_way(osmium.osm.mutable.Way(id=wid, nodes=[1, 2, 3], tags=tags, version=1))
    writer.close()
    bbox = BoundingBox(north=41.9, south=41.87, east=-87.62, west=-87.64)

    def kept(network_type):
        out = tmp_path / f"out_{network_type}.osm"
        written, _, _, _, dropped = _slice_pbf_to_xml(src, bbox, out, network_type)
        ids = sorted(int(w.get("id")) for w in ET.parse(out).getroot().iter("way"))
        return written, dropped, ids

    assert kept("drive") == (1, 3, [10])
    assert kept("drive_service") == (2, 2, [10, 13])
    assert kept("all") == (4, 0, [10, 11, 12, 13])

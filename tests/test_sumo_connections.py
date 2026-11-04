"""
Every move the shared routes make must exist in SUMO's compiled network.

The shared routes may make any move OSM does not restrict, U-turns included,
and MATSim drives them as given. netconvert guesses each junction's
connections and leaves some of those moves out; SUMO then still loads the
route (--ignore-route-errors) but strands the vehicle at the missing move
until a jam teleport carries it on. The adapter declares every route move in
connections.con.xml and fails prep if net.net.xml still lacks one. The unit
tests pin the three helpers; the slow test runs netconvert on a bundle.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from adapters.sumo.sumo_adapter import (
    build_sumo_connections_xml,
    missing_route_moves,
    prepare_sumo_inputs,
    route_moves,
)

from .conftest import is_arm64_netconvert_crash

# Same layout build_sumo_routes_xml writes, one-edge route and a U-turn included.
ROUTES_XML = """\
<routes>
  <vehicle id="veh_t1" type="simforge_car" depart="25200">
    <route id="r_t1" edges="l1 l2 l3"/>
  </vehicle>
  <vehicle id="veh_t2" type="simforge_car" depart="25210">
    <route id="r_t2" edges="l2 l3"/>
  </vehicle>
  <vehicle id="veh_t3" type="simforge_car" depart="25220">
    <route id="r_t3" edges="l9"/>
  </vehicle>
  <vehicle id="veh_t4" type="simforge_car" depart="25230">
    <route id="r_t4" edges="l3 l1 l3"/>
  </vehicle>
</routes>
"""

NET_XML = """\
<net>
  <edge id=":n1_0" function="internal"><lane id=":n1_0_0" index="0"/></edge>
  <edge id="l1" from="n0" to="n1"><lane id="l1_0" index="0"/></edge>
  <connection from="l1" to="l2" fromLane="0" toLane="0" via=":n1_0_0"/>
  <connection from=":n1_0" to="l3" fromLane="0" toLane="0"/>
  <connection from="l2" to="l3" fromLane="1" toLane="0"/>
</net>
"""


def test_route_moves_are_unique_and_sorted():
    assert route_moves(ROUTES_XML) == [("l1", "l2"), ("l1", "l3"), ("l2", "l3"), ("l3", "l1")]


def test_route_moves_empty_for_one_edge_routes():
    assert route_moves('<routes><route id="r_t3" edges="l9"/></routes>') == []


def test_connections_xml_declares_every_move():
    moves = route_moves(ROUTES_XML)
    root = ET.fromstring(build_sumo_connections_xml(moves))
    assert root.tag == "connections"
    assert [(c.get("from"), c.get("to")) for c in root] == moves
    # Lanes are left to netconvert.
    assert all(set(c.attrib) == {"from", "to"} for c in root)


def test_missing_route_moves_ignores_internal_connections(tmp_path: Path):
    net = tmp_path / "net.net.xml"
    net.write_text(NET_XML)
    # (:n1_0, l3) is internal and must not count as the move l1 -> l3.
    assert missing_route_moves(net, [("l1", "l2"), ("l1", "l3"), ("l2", "l3")]) == [("l1", "l3")]


@pytest.mark.slow
@pytest.mark.requires_sumo
def test_prepared_network_has_every_route_move(bundled_scenario: Path, tmp_path: Path):
    out = tmp_path / "sumo_out"
    try:
        prepare_sumo_inputs(bundled_scenario, out)
    except RuntimeError as exc:
        if is_arm64_netconvert_crash(exc):
            pytest.skip(f"arm64 netconvert can't process {bundled_scenario.name}")
        raise
    moves = route_moves((out / "routes.rou.xml").read_text(encoding="utf-8"))
    assert moves, "the bundle's routes should make at least one move"
    declared = [(c.get("from"), c.get("to"))
                for c in ET.parse(out / "connections.con.xml").getroot()]
    assert declared == moves
    assert missing_route_moves(out / "net.net.xml", moves) == []

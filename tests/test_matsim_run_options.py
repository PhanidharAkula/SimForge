"""Fast tests for the MATSim options added for the T-ITS revision protocol.

Covers where a routed trip ends (end_link_mode), the SUMO-meso link
capacity option (link_capacity_tau_s) and extra qsim params. Everything
runs on a four-node toy network, so no scenario bundle or Java is needed.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from adapters.matsim.matsim_adapter import (
    MATSimConfig,
    build_matsim_config_xml,
    build_matsim_network_xml,
    build_matsim_plans_xml,
    sumo_meso_lane_capacity,
)

# A -> B -> C -> D with every link also present in reverse. Link order
# matters: the start and legacy end links are picked by first match.
LINKS = [
    {"id": "l_ab", "from": "A", "to": "B", "length": 100.0, "speed": 13.89, "lanes": 1},
    {"id": "l_ba", "from": "B", "to": "A", "length": 100.0, "speed": 13.89, "lanes": 1},
    {"id": "l_bc", "from": "B", "to": "C", "length": 200.0, "speed": 8.33, "lanes": 2},
    {"id": "l_cb", "from": "C", "to": "B", "length": 200.0, "speed": 8.33, "lanes": 2},
    {"id": "l_dc", "from": "D", "to": "C", "length": 150.0, "speed": 22.22, "lanes": 3},
    {"id": "l_cd", "from": "C", "to": "D", "length": 150.0, "speed": 22.22, "lanes": 3},
]
NODES = {n: {"x": float(i), "y": 0.0} for i, n in enumerate("ABCD")}


@pytest.fixture
def demand_csv(tmp_path: Path) -> Path:
    p = tmp_path / "demand.csv"
    p.write_text(
        "trip_id,origin_node_id,destination_node_id,departure_time_s,mode\n"
        "t1,B,D,25200,car\n"
    )
    return p


def _plan(xml_text: str):
    person = ET.fromstring(xml_text).find("person")
    acts = person.findall("plan/activity")
    route = person.find("plan/leg/route")
    return acts, route


class TestEndLinkMode:
    def test_route_mode_drives_exactly_the_shared_route(self, demand_csv):
        xml_text = build_matsim_plans_xml(
            demand_csv, LINKS, {"t1"},
            canonical_routes={"t1": ["B", "C", "D"]},
        )
        acts, route = _plan(xml_text)
        # Departs from the end of l_ab (not driven), then drives l_bc and l_cd,
        # the same two links SUMO's route has, and arrives on l_cd.
        assert route.text.split() == ["l_ab", "l_bc", "l_cd"]
        assert route.get("start_link") == "l_ab"
        assert route.get("end_link") == "l_cd"
        assert acts[0].get("link") == "l_ab"
        assert acts[1].get("link") == "l_cd"

    def test_legacy_mode_reproduces_the_extra_end_link(self, demand_csv):
        xml_text = build_matsim_plans_xml(
            demand_csv, LINKS, {"t1"},
            canonical_routes={"t1": ["B", "C", "D"]},
            end_link_mode="legacy",
        )
        acts, route = _plan(xml_text)
        # l_dc is the first link leaving D, the reverse of the last route link.
        assert route.text.split() == ["l_ab", "l_bc", "l_cd", "l_dc"]
        assert route.get("end_link") == "l_dc"
        assert acts[1].get("link") == "l_dc"

    def test_unknown_mode_is_rejected(self, demand_csv):
        with pytest.raises(ValueError, match="end_link_mode"):
            build_matsim_plans_xml(
                demand_csv, LINKS, {"t1"},
                canonical_routes={"t1": ["B", "C", "D"]},
                end_link_mode="shortest",
            )


class TestLinkCapacity:
    def _capacities(self, xml_text: str) -> dict:
        root = ET.fromstring(xml_text)
        return {l.get("id"): float(l.get("capacity")) for l in root.iter("link")}

    def test_default_is_1800_per_lane(self):
        caps = self._capacities(build_matsim_network_xml(NODES, LINKS))
        assert caps == {"l_ab": 1800, "l_ba": 1800, "l_bc": 3600,
                        "l_cb": 3600, "l_dc": 5400, "l_cd": 5400}

    def test_sumo_meso_formula(self):
        caps = self._capacities(build_matsim_network_xml(NODES, LINKS, capacity_tau_s=1.73))
        for link in LINKS:
            expected = link["lanes"] * 3600.0 / (1.73 + 7.5 / link["speed"])
            assert caps[link["id"]] == pytest.approx(expected, abs=0.01)

    def test_formula_values_match_the_local_sumo_measurement(self):
        # Queue-discharge rates SUMO 1.26.0 meso sustained in the saturated
        # corridor test (masters/paper_ieee_revision_1/analysis/
        # meso_capacity_test): 1,372 / 1,607 / 1,750 veh/h per lane.
        assert sumo_meso_lane_capacity(8.33, 1.73) == pytest.approx(1369, abs=1)
        assert sumo_meso_lane_capacity(13.89, 1.73) == pytest.approx(1586, abs=1)
        assert sumo_meso_lane_capacity(22.22, 1.73) == pytest.approx(1741, abs=1)


class TestQsimParams:
    def _qsim(self, cfg: MATSimConfig) -> list:
        root = ET.fromstring(build_matsim_config_xml(cfg).split("\n", 2)[2])
        mod = next(m for m in root.iter("module") if m.get("name") == "qsim")
        return [(p.get("name"), p.get("value")) for p in mod.iter("param")]

    def test_defaults_keep_the_published_qsim_block(self):
        assert self._qsim(MATSimConfig()) == [
            ("startTime", "00:00:00"), ("endTime", "30:00:00"),
            ("flowCapacityFactor", "1.0"), ("storageCapacityFactor", "1.0"),
            ("numberOfThreads", "4"), ("mainMode", "car"),
            ("vehiclesSource", "modeVehicleTypesFromVehiclesData"),
            ("simStarttimeInterpretation", "onlyUseStarttime"),
        ]

    def test_override_in_place_and_append(self):
        params = self._qsim(MATSimConfig(
            end_time_s=36000,
            qsim_params={"stuckTime": "300", "numberOfThreads": "8"},
        ))
        names = [n for n, _ in params]
        assert names.count("endTime") == 1 and names.count("numberOfThreads") == 1
        assert dict(params)["endTime"] == "10:00:00"
        assert dict(params)["numberOfThreads"] == "8"
        assert params[-1] == ("stuckTime", "300")


class TestReplanning:
    """The strategy module and output intervals (MATSim replanning, R2.1)."""

    def _root(self, cfg: MATSimConfig):
        return ET.fromstring(build_matsim_config_xml(cfg).split("\n", 2)[2])

    def _strategy(self, cfg: MATSimConfig):
        mod = next(m for m in self._root(cfg).iter("module") if m.get("name") == "strategy")
        params = [(p.get("name"), p.get("value")) for p in mod.findall("param")]
        sets = [{p.get("name"): p.get("value") for p in s.findall("param")} for s in mod.findall("parameterset")]
        return params, sets

    def _controler(self, cfg: MATSimConfig):
        mod = next(m for m in self._root(cfg).iter("module") if m.get("name") == "controler")
        return {p.get("name"): p.get("value") for p in mod.findall("param")}

    def test_defaults_keep_the_published_strategy_block(self):
        params, sets = self._strategy(MATSimConfig())
        assert params == [("maxAgentPlanMemorySize", "1")]
        assert sets == [{"strategyName": "BestScore", "weight": "1.0"}]
        ctl = self._controler(MATSimConfig())
        assert ctl["lastIteration"] == "0"
        assert ctl["writeEventsInterval"] == "1" and ctl["writePlansInterval"] == "1"

    def test_replanning_options(self):
        cfg = MATSimConfig(iterations=100, strategies=[("ChangeExpBeta", 0.9), ("ReRoute", 0.1)],
                           max_plan_memory=5, innovation_off_fraction=0.8, write_interval=100)
        params, sets = self._strategy(cfg)
        assert params == [("maxAgentPlanMemorySize", "5"), ("fractionOfIterationsToDisableInnovation", "0.8")]
        assert sets == [{"strategyName": "ChangeExpBeta", "weight": "0.9"},
                        {"strategyName": "ReRoute", "weight": "0.1"}]
        ctl = self._controler(cfg)
        assert ctl["lastIteration"] == "100"
        assert ctl["writeEventsInterval"] == "100" and ctl["writePlansInterval"] == "100"

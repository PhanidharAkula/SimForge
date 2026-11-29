"""Fastest-route routing (pipeline/network/routing.py) and the shared routes' algorithm switch.

Toy graphs and a four-node toy bundle, so everything runs in well under a second.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from pipeline.network.routing import (
    fastest_path,
    fastest_path_with_restrictions,
    free_flow_time_s,
)


class _Link:
    def __init__(self, lid: str):
        self.id = lid


def _graph(links):
    """links: list of (id, from, to, cost) -> adjacency, edge_lookup, link_cost."""
    adjacency, edge_lookup, cost = {}, {}, {}
    for lid, u, v, c in links:
        adjacency.setdefault(u, []).append(v)
        edge_lookup[(u, v)] = _Link(lid)
        cost[lid] = c
    return adjacency, edge_lookup, cost


# A to D: the direct link is one hop but slow; A-B-C-D is three hops and fast.
DIRECT_VS_DETOUR = [
    ("ad", "A", "D", 200.0),
    ("ab", "A", "B", 5.0), ("bc", "B", "C", 5.0), ("cd", "C", "D", 5.0),
]


def test_free_flow_time_and_floors():
    assert free_flow_time_s(100.0, 10.0) == pytest.approx(10.0)
    assert free_flow_time_s(0.0, 10.0) == pytest.approx(0.01)   # length floored at 0.1 m
    assert free_flow_time_s(100.0, 0.0) == pytest.approx(1000.0)  # speed floored at 0.1 m/s


def test_picks_the_faster_path_even_with_more_links():
    adj, el, cost = _graph(DIRECT_VS_DETOUR)
    assert fastest_path(origin="A", dest="D", adjacency=adj, edge_lookup=el, link_cost=cost) == ["A", "B", "C", "D"]
    assert fastest_path_with_restrictions(origin="A", dest="D", adjacency=adj, edge_lookup=el,
                                          forbidden_moves={}, link_cost=cost) == ["A", "B", "C", "D"]


def test_turn_restriction_forces_the_slower_path():
    adj, el, cost = _graph(DIRECT_VS_DETOUR)
    forbidden = {("C", "bc"): frozenset({"cd"})}  # arriving at C on bc, you may not take cd
    path = fastest_path_with_restrictions(origin="A", dest="D", adjacency=adj, edge_lookup=el,
                                          forbidden_moves=forbidden, link_cost=cost)
    assert path == ["A", "D"]


def test_restriction_that_disconnects_returns_none_and_unrestricted_fallback_works():
    adj, el, cost = _graph([("ab", "A", "B", 1.0), ("bc", "B", "C", 1.0)])
    forbidden = {("B", "ab"): frozenset({"bc"})}
    assert fastest_path_with_restrictions(origin="A", dest="C", adjacency=adj, edge_lookup=el,
                                          forbidden_moves=forbidden, link_cost=cost) is None
    assert fastest_path(origin="A", dest="C", adjacency=adj, edge_lookup=el, link_cost=cost) == ["A", "B", "C"]


def test_restriction_respecting_detour_through_a_loop():
    # A-B-C is banned at B; the only legal way to C is A-B-E-B-C... through the B-E-B loop,
    # which only a search over (node, arrival link) states can find.
    adj, el, cost = _graph([("ab", "A", "B", 1.0), ("bc", "B", "C", 1.0),
                            ("be", "B", "E", 1.0), ("eb", "E", "B", 1.0)])
    forbidden = {("B", "ab"): frozenset({"bc"})}
    path = fastest_path_with_restrictions(origin="A", dest="C", adjacency=adj, edge_lookup=el,
                                          forbidden_moves=forbidden, link_cost=cost)
    assert path == ["A", "B", "E", "B", "C"]


def test_equal_cost_tie_goes_to_the_link_listed_first():
    # Two equal-cost routes A-B-D and A-C-D; the network lists A->B first.
    links = [("ab", "A", "B", 5.0), ("ac", "A", "C", 5.0), ("bd", "B", "D", 5.0), ("cd", "C", "D", 5.0)]
    adj, el, cost = _graph(links)
    for _ in range(3):
        assert fastest_path(origin="A", dest="D", adjacency=adj, edge_lookup=el, link_cost=cost) == ["A", "B", "D"]
    adj2, el2, cost2 = _graph([links[1], links[0], links[3], links[2]])
    assert fastest_path(origin="A", dest="D", adjacency=adj2, edge_lookup=el2, link_cost=cost2) == ["A", "C", "D"]


def test_origin_equals_destination_and_unreachable():
    adj, el, cost = _graph(DIRECT_VS_DETOUR)
    assert fastest_path(origin="A", dest="A", adjacency=adj, edge_lookup=el, link_cost=cost) == ["A"]
    assert fastest_path(origin="D", dest="A", adjacency=adj, edge_lookup=el, link_cost=cost) is None


# --------------------------------------------------------------------------------------------
# The shared canonical routes: algorithm switch and cache
# --------------------------------------------------------------------------------------------

def _toy_bundle(root: Path) -> Path:
    """Strongly connected four-node network where BFS and fastest routing disagree for A->D."""
    links = [("ad", "A", "D", 1000.0, 5.0), ("ab", "A", "B", 100.0, 20.0), ("bc", "B", "C", 100.0, 20.0),
             ("cd", "C", "D", 100.0, 20.0), ("da", "D", "A", 1000.0, 5.0), ("dc", "D", "C", 100.0, 20.0),
             ("cb", "C", "B", 100.0, 20.0), ("ba", "B", "A", 100.0, 20.0)]
    nodes = "".join(f'<node id="{n}" x="{i}.0" y="0.0"/>' for i, n in enumerate("ABCD"))
    lx = "".join(f'<link id="{i}" from="{u}" to="{v}" length="{l}" lanes="1" speed_limit="{s}"/>'
                 for i, u, v, l, s in links)
    root.mkdir(parents=True, exist_ok=True)
    (root / "network.xml").write_text(f"<network><nodes>{nodes}</nodes><links>{lx}</links></network>")
    (root / "demand.csv").write_text(
        "trip_id,origin_node_id,destination_node_id,departure_time_s,mode\nt1,A,D,25200,car\n")
    return root


def test_shared_routes_default_to_fastest_and_bfs_stays_available(tmp_path: Path):
    from adapters.common.canonical_routes import compute_canonical_routes
    b = _toy_bundle(tmp_path / "bundle")
    fastest = compute_canonical_routes(scenario_dir=b, feasible_trip_ids={"t1"}, progress=False)
    bfs = compute_canonical_routes(scenario_dir=b, feasible_trip_ids={"t1"}, progress=False, algorithm="bfs")
    assert fastest == {"t1": ["A", "B", "C", "D"]}
    assert bfs == {"t1": ["A", "D"]}
    with pytest.raises(ValueError, match="algorithm"):
        compute_canonical_routes(scenario_dir=b, feasible_trip_ids={"t1"}, algorithm="dijkstra")


def test_cache_keeps_the_algorithms_apart(tmp_path: Path):
    from adapters.common.canonical_routes import compute_canonical_routes
    b = _toy_bundle(tmp_path / "bundle")
    cache = tmp_path / "cache"
    compute_canonical_routes(scenario_dir=b, feasible_trip_ids={"t1"}, cache_root=cache, progress=False)
    compute_canonical_routes(scenario_dir=b, feasible_trip_ids={"t1"}, cache_root=cache, progress=False,
                             algorithm="bfs")
    files = sorted(cache.glob("canonical_routes_*.jsonl"))
    assert len(files) == 2
    headers = sorted((json.loads(f.read_text().splitlines()[0])["algorithm"],
                      json.loads(f.read_text().splitlines()[0])["version"]) for f in files)
    assert headers == [("bfs", 1), ("fastest", 2)]
    # Served from cache, each algorithm still gets its own routes.
    assert compute_canonical_routes(scenario_dir=b, feasible_trip_ids={"t1"}, cache_root=cache,
                                    progress=False) == {"t1": ["A", "B", "C", "D"]}
    assert compute_canonical_routes(scenario_dir=b, feasible_trip_ids={"t1"}, cache_root=cache,
                                    progress=False, algorithm="bfs") == {"t1": ["A", "D"]}


def test_bfs_cache_key_is_unchanged_from_v1(tmp_path: Path):
    """v1 route caches (e.g. the large-tier ones on OSC) must still be found for algorithm="bfs"."""
    import hashlib
    from adapters.common.canonical_routes import _cache_key
    b = _toy_bundle(tmp_path / "bundle")
    h = hashlib.sha256()
    h.update(b"canonical_routes_v1\0")
    h.update(b"network:\0")
    h.update((b / "network.xml").read_bytes())
    h.update(b"\0demand:\0")
    h.update((b / "demand.csv").read_bytes())
    h.update(b"\0feasible:\0")
    h.update(b"t1\n")
    assert _cache_key(network_path=b / "network.xml", demand_path=b / "demand.csv",
                      feasible_trip_ids={"t1"}, algorithm="bfs") == h.hexdigest()
    assert _cache_key(network_path=b / "network.xml", demand_path=b / "demand.csv",
                      feasible_trip_ids={"t1"}) != h.hexdigest()

"""
MATSim adapter for SimForge.

MATSim is an activity-based mesoscopic simulator: it models agents and the
daily activity plans they follow, not just vehicles. This adapter turns a
canonical bundle into MATSim's input formats.

Where it differs from SUMO:
- agents, not vehicles
- activity plans, not bare OD trips
- a queue-based mesoscopic traffic model
- normally iterates with replanning, which we switch off so the comparison
  is a single run

Usage:
    from adapters.matsim import prepare_matsim_inputs
    prepare_matsim_inputs("scenarios/chicago_1k_car", "out/matsim")
"""

import csv
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from xml.etree import ElementTree as ET
import logging

from adapters.common import feasibility as _feasibility

logger = logging.getLogger(__name__)


@dataclass
class MATSimConfig:
    """Configuration options for MATSim execution."""
    # Simulation settings
    iterations: int = 0  # 0 = single iteration (no replanning)
    flow_capacity_factor: float = 1.0
    storage_capacity_factor: float = 1.0
    
    # Time settings (in seconds from midnight)
    start_time_s: int = 0
    end_time_s: int = 108000  # 30 hours to capture late arrivals
    
    # Memory settings
    java_heap_gb: int = 4

    # Extra or overriding <module name="qsim"> params, e.g.
    # {"stuckTime": "300"}. Values are written verbatim.
    qsim_params: Dict[str, str] = field(default_factory=dict)

    # Link capacity. None keeps lanes * 1800 veh/h. A number tau (seconds)
    # sets each link to SUMO meso's per-lane rate for its speed limit,
    # lanes * 3600 / (tau + effective car length / speed), the formula in
    # SUMO 1.26.0 MESegment.h (tauWithVehLength), so both engines can run
    # on the same capacity.
    link_capacity_tau_s: Optional[float] = None

    # Where a routed trip ends. "route" ends on the last link of the shared
    # route, so MATSim drives exactly the links SUMO drives. "legacy" keeps
    # the pre-revision behaviour: an extra end link picked by lookup order,
    # driven in full after the route (reproduces the published v1 runs).
    end_link_mode: str = "route"

    # Replanning. None keeps the published strategy block (BestScore only,
    # plan memory 1), under which agents never change their plans whatever
    # `iterations` says. A list of (strategyName, weight) pairs turns MATSim's
    # replanning loop on, e.g. [("ChangeExpBeta", 0.9), ("ReRoute", 0.1)].
    strategies: Optional[List[Tuple[str, float]]] = None
    max_plan_memory: int = 1
    # Share of iterations after which innovative strategies such as ReRoute
    # stop and agents only choose among the plans they have (MATSim's
    # fractionOfIterationsToDisableInnovation); None leaves MATSim's default.
    innovation_off_fraction: Optional[float] = None
    # Write events and plans every N iterations; 1 (every iteration) is the
    # published setting. A long replanning run sets it high to save disk.
    write_interval: int = 1

    def to_dict(self) -> dict:
        return {
            "iterations": self.iterations,
            "flow_capacity_factor": self.flow_capacity_factor,
            "storage_capacity_factor": self.storage_capacity_factor,
            "start_time_s": self.start_time_s,
            "end_time_s": self.end_time_s,
            "java_heap_gb": self.java_heap_gb,
            "qsim_params": dict(self.qsim_params),
            "link_capacity_tau_s": self.link_capacity_tau_s,
            "end_link_mode": self.end_link_mode,
            "strategies": None if self.strategies is None else [list(s) for s in self.strategies],
            "max_plan_memory": self.max_plan_memory,
            "innovation_off_fraction": self.innovation_off_fraction,
            "write_interval": self.write_interval,
        }


def find_matsim_jar() -> Optional[Path]:
    """Look for the MATSim JAR in the usual places."""
    import os
    
    possible_paths = [
        Path("/opt/matsim/matsim.jar"),
        Path("/usr/local/share/matsim/matsim.jar"),
        Path.home() / "matsim" / "matsim.jar",
        Path.home() / ".local" / "share" / "matsim" / "matsim.jar",
    ]
    
    # Check MATSIM_HOME environment variable
    matsim_home = os.environ.get("MATSIM_HOME")
    if matsim_home:
        possible_paths.insert(0, Path(matsim_home) / "matsim.jar")
        # Also check for matsim-{version}.jar pattern. Path.glob has no
        # guaranteed order, so sort by name and insert in that order; the
        # last-sorted (highest version) ends up at index 0 and wins
        # deterministically across runs and filesystems.
        home_jars = sorted(
            (j for j in Path(matsim_home).glob("matsim-*.jar")
             if "sources" not in j.name),
            key=lambda p: p.name,
        )
        if len(home_jars) > 1:
            logger.warning(
                "Multiple MATSim JARs in MATSIM_HOME (%s); choosing %s",
                matsim_home, home_jars[-1].name,
            )
        for jar in home_jars:
            possible_paths.insert(0, jar)

    # Check lib/ folder in project root (relative to this file)
    project_lib = Path(__file__).parent.parent.parent / "lib"
    if project_lib.exists():
        for version_dir in sorted(project_lib.glob("matsim-*"), key=lambda p: p.name):
            if version_dir.is_dir():
                lib_jars = sorted(
                    (j for j in version_dir.glob("matsim-*.jar")
                     if "sources" not in j.name),
                    key=lambda p: p.name,
                )
                if len(lib_jars) > 1:
                    logger.warning(
                        "Multiple MATSim JARs in %s; choosing %s",
                        version_dir, lib_jars[-1].name,
                    )
                for jar in lib_jars:
                    possible_paths.insert(0, jar)
    
    for p in possible_paths:
        if p.exists():
            return p
    
    # Check for any matsim*.jar in current directory, sorted so the choice
    # does not depend on filesystem iteration order.
    cwd_jars = sorted(Path(".").glob("matsim*.jar"), key=lambda p: p.name)
    if cwd_jars:
        return cwd_jars[-1]

    return None


def check_java_available() -> Tuple[bool, str]:
    """Is Java on PATH, and if so what version."""
    try:
        result = subprocess.run(
            ["java", "-version"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False
        )
        # Java version is typically in stderr
        version_output = result.stderr or result.stdout
        if "version" in version_output.lower():
            # Extract version number
            lines = version_output.strip().split("\n")
            return True, lines[0] if lines else "unknown"
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass
    
    return False, "Java not found"


def seconds_to_time_string(seconds: int) -> str:
    """Convert seconds since midnight to HH:MM:SS format.

    A negative input (e.g. a malformed bundle with a negative
    departure_time_s) would otherwise produce an unparseable string like
    '-1:59:59' because of Python's floored division and modulo, so clamp to
    zero first and emit a valid '00:00:00'.
    """
    if seconds < 0:
        seconds = 0
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def load_canonical_network(network_path: Path) -> Tuple[Dict, List]:
    """Read network.xml, hand back its nodes and links."""
    tree = ET.parse(network_path)
    root = tree.getroot()
    
    nodes = {}
    nodes_elem = root.find("nodes")
    if nodes_elem is not None:
        for node_elem in nodes_elem.findall("node"):
            node_id = node_elem.get("id")
            if node_id:
                nodes[node_id] = {
                    "id": node_id,
                    "x": float(node_elem.get("x", 0)),
                    "y": float(node_elem.get("y", 0)),
                }
    
    links = []
    links_elem = root.find("links")
    if links_elem is not None:
        for link_elem in links_elem.findall("link"):
            link_id = link_elem.get("id")
            if link_id:
                links.append({
                    "id": link_id,
                    "from": link_elem.get("from"),
                    "to": link_elem.get("to"),
                    "length": float(link_elem.get("length", 100)),
                    "speed": float(link_elem.get("speed_limit", 13.9)),
                    "lanes": int(link_elem.get("lanes", 1)),
                })
    
    return nodes, links


def clean_network(nodes: Dict, links: List) -> tuple:
    """Keep only the largest SCC, drop everything else.

    Returns (filtered_nodes, filtered_links, reachable_node_ids).
    """
    from pipeline.network.scc import compute_largest_scc

    # Use the shared SCC routine so the adapter's feasibility filter cannot
    # drift from the demand generators and the other engines. It wants the
    # node ids as a Set[str] and the edges as a List[Tuple[str, str]], so
    # adapt our dict/list-of-dict inputs here. Self-loops are dropped, which
    # matches the local implementation this replaced.
    node_ids: Set[str] = set(nodes.keys())
    edges: List[Tuple[str, str]] = [
        (l["from"], l["to"]) for l in links if l["from"] != l["to"]
    ]
    reachable = compute_largest_scc(node_ids, edges)

    filtered_nodes = {nid: n for nid, n in nodes.items() if nid in reachable}
    filtered_links = [
        l for l in links
        if l["from"] in reachable and l["to"] in reachable and l["from"] != l["to"]
    ]

    removed_nodes = len(nodes) - len(filtered_nodes)
    removed_links = len(links) - len(filtered_links)
    if removed_nodes > 0 or removed_links > 0:
        logger.info(
            "  Network cleaning: kept %d/%d nodes, %d/%d links "
            "(removed %d nodes, %d links from disconnected components)",
            len(filtered_nodes), len(nodes), len(filtered_links), len(links),
            removed_nodes, removed_links
        )

    return filtered_nodes, filtered_links, reachable


def build_matsim_link_indices(
    valid_links: List[dict], link_adjacency: dict,
) -> Dict[str, object]:
    """Pre-build the O(1) lookup tables used to find links per trip.

    The old code did a per-trip O(N) linear scan; this builds the index
    once up front and then every trip is a dict lookup. On chicago_200k_car
    (~1M links, 200K trips) that scan used to burn ~64 h in find_link_for_*,
    and it's under a second now. The output is byte-identical because each
    table records the *first* match in the original ``valid_links`` order,
    which is exactly what the linear scan returned.

    Returns a dict of five lookup tables plus one fallback link id:

    - ``nodes_with_outgoing``: set of node_ids that appear as a from-node
      in at least one link (i.e., have outgoing edges).
    - ``origin_links_by_to_first``: node_id -> first link_id where
      link.to == node_id.
    - ``origin_links_by_from_filt_first``: node_id -> first link_id where
      link.from == node_id AND link.to in nodes_with_outgoing (the
      "second priority" filter of the old find_link_for_origin).
    - ``origin_links_touching_first``: node_id -> first link_id where
      link.to == node_id OR link.from == node_id (the fallback).
    - ``dest_links_by_from_first``: node_id -> first link_id where
      link.from == node_id (the primary destination priority).
    - ``dest_links_by_to_first``: node_id -> first link_id where
      link.to == node_id (the destination fallback).
    - ``fallback_link_id``: links[0]["id"] when every other lookup misses.
    """
    nodes_with_outgoing = set(link_adjacency.keys())

    origin_links_by_to_first: Dict[str, str] = {}
    origin_links_by_from_filt_first: Dict[str, str] = {}
    origin_links_touching_first: Dict[str, str] = {}
    dest_links_by_from_first: Dict[str, str] = {}
    dest_links_by_to_first: Dict[str, str] = {}

    for link in valid_links:
        lid = link["id"]
        tt = link["to"]
        ff = link["from"]
        if tt not in origin_links_by_to_first:
            origin_links_by_to_first[tt] = lid
        if tt in nodes_with_outgoing and ff not in origin_links_by_from_filt_first:
            origin_links_by_from_filt_first[ff] = lid
        if tt not in origin_links_touching_first:
            origin_links_touching_first[tt] = lid
        if ff not in origin_links_touching_first:
            origin_links_touching_first[ff] = lid
        if ff not in dest_links_by_from_first:
            dest_links_by_from_first[ff] = lid
        if tt not in dest_links_by_to_first:
            dest_links_by_to_first[tt] = lid

    return {
        "nodes_with_outgoing": nodes_with_outgoing,
        "origin_links_by_to_first": origin_links_by_to_first,
        "origin_links_by_from_filt_first": origin_links_by_from_filt_first,
        "origin_links_touching_first": origin_links_touching_first,
        "dest_links_by_from_first": dest_links_by_from_first,
        "dest_links_by_to_first": dest_links_by_to_first,
        "fallback_link_id": valid_links[0]["id"] if valid_links else None,
    }


def find_link_for_origin(node_id: str, idx: Dict[str, object]) -> Optional[str]:
    """The O(1) lookup; see ``build_matsim_link_indices`` for the tables it
    reads. Byte-for-byte the same answer the old linear scan gave.

    A MATSim agent departs from the TO-node of its activity link, so we want
    a link whose TO-node is the origin and that has somewhere to go next.
    """
    nodes_with_outgoing = idx["nodes_with_outgoing"]
    # First choice: a link ending at the origin (TO=origin) that has outgoing edges.
    if node_id in nodes_with_outgoing:
        link_id = idx["origin_links_by_to_first"].get(node_id)
        if link_id is not None:
            return link_id
    # Second choice: a link starting at the origin (FROM=origin) whose TO end can go on.
    link_id = idx["origin_links_by_from_filt_first"].get(node_id)
    if link_id is not None:
        return link_id
    # Last resort: any link touching the node at all.
    link_id = idx["origin_links_touching_first"].get(node_id)
    if link_id is not None:
        return link_id
    return idx["fallback_link_id"]


def find_link_for_destination(node_id: str, idx: Dict[str, object]) -> Optional[str]:
    """The O(1) lookup; see ``build_matsim_link_indices``.

    MATSim routes from the origin's TO-node to the destination's FROM-node,
    so we want a link whose FROM-node is the destination, falling back to its
    TO-node.
    """
    link_id = idx["dest_links_by_from_first"].get(node_id)
    if link_id is not None:
        return link_id
    link_id = idx["dest_links_by_to_first"].get(node_id)
    if link_id is not None:
        return link_id
    return idx["fallback_link_id"]


def build_matsim_vehicles_xml() -> str:
    """Build MATSim vehicles.xml with the shared SimForge car type.

    Since V11 the numbers come from ``adapters/common/vehicle_types.py``, so
    all three engines agree on the car. MATSim's ``length`` here is the
    effective spacing (body plus comfort gap), which is its convention and
    matches SUMO's ``length + minGap``.
    """
    from adapters.common.vehicle_types import matsim_vehicle_type_xml
    return matsim_vehicle_type_xml()


def sumo_meso_lane_capacity(speed_mps: float, tau_s: float) -> float:
    """SUMO meso's per-lane rate in veh/h for one speed limit.

    SUMO 1.26.0 (MESegment.h, tauWithVehLength) spaces departures from a
    segment by tau * vehicle tau + lengthWithGap / speed limit, with the
    speed floored at 0.05 m/s. Our car has vehicle tau 1.0 and
    lengthWithGap 7.5 m, so one lane passes 3600 / (tau + 7.5 / speed)
    vehicles per hour.
    """
    from adapters.common.vehicle_types import CAR_EFFECTIVE_LENGTH_M
    return 3600.0 / (tau_s + CAR_EFFECTIVE_LENGTH_M / max(0.05, speed_mps))


def build_matsim_network_xml(
    nodes: Dict, links: List, capacity_tau_s: Optional[float] = None,
) -> str:
    """Build MATSim network.xml from the canonical nodes and links.

    ``capacity_tau_s`` None writes lanes * 1800 veh/h on every link; a
    number writes SUMO meso's rate for that link's speed limit instead
    (see ``sumo_meso_lane_capacity``).
    """
    lines = []
    lines.append('<?xml version="1.0" encoding="utf-8"?>')
    lines.append('<!DOCTYPE network SYSTEM "http://www.matsim.org/files/dtd/network_v2.dtd">')
    lines.append('<network name="simforge_network">')
    
    # Nodes
    lines.append('  <nodes>')
    for node_id, node in sorted(nodes.items()):
        lines.append(f'    <node id="{node_id}" x="{node["x"]}" y="{node["y"]}"/>')
    lines.append('  </nodes>')
    
    # capperiod sets the window the capacity number applies to.
    # MATSim rejects self-loops (from == to), so drop them.
    valid_links = [link for link in links if link["from"] != link["to"]]

    lines.append('  <links capperiod="01:00:00">')
    for link in valid_links:
        # Capacity = lanes * 1800 veh/h, a typical saturation flow, unless
        # the caller asked for SUMO meso's speed-dependent rate.
        lanes = max(1, link["lanes"])  # at least one lane
        if capacity_tau_s is None:
            capacity = lanes * 1800
        else:
            capacity = f"{lanes * sumo_meso_lane_capacity(link['speed'], capacity_tau_s):.2f}"
        length = max(1.0, link["length"])  # floor at 1 m
        # modes="car" is what makes the link routable.
        lines.append(
            f'    <link id="{link["id"]}" '
            f'from="{link["from"]}" to="{link["to"]}" '
            f'length="{length:.2f}" '
            f'freespeed="{link["speed"]:.2f}" '
            f'capacity="{capacity}" '
            f'permlanes="{lanes}" '
            f'modes="car"/>'
        )
    lines.append('  </links>')
    
    lines.append('</network>')
    return "\n".join(lines)


class _LinkRef:
    """Tiny shim so MATSim's dict-style links work with the generic
    `pipeline.network.routing.fastest_path_with_restrictions` router,
    which just wants each edge_lookup value to have an `.id`."""
    __slots__ = ("id",)

    def __init__(self, link_id: str):
        self.id = link_id


def build_matsim_plans_xml(
    demand_path: Path,
    links: List,
    feasible: Set[str],
    network_path: Optional[Path] = None,
    canonical_routes: Optional[Dict[str, List[str]]] = None,
    end_link_mode: str = "route",
) -> str:
    """Build MATSim plans.xml from demand.csv.

    Only trips in ``feasible`` (the shared cross-engine set) get written, so
    MATSim runs the same trips as everyone else.

    ``end_link_mode`` decides where a routed trip ends. With "route" the
    trip ends on the last link of the shared route, so the links MATSim
    drives are exactly the SUMO route (MATSim departs from the end of the
    start link and drives its end link in full). With "legacy" the trip
    ends on an extra link that starts at the destination node, picked by
    lookup order; MATSim then drives that link too, which is how the
    published v1 runs were built.

    Like the SUMO adapter, routes come from one of two places. If
    ``canonical_routes`` is passed in (the shared output of
    ``adapters.common.canonical_routes.compute_canonical_routes``), we look
    up each trip's path there and skip our own routing; both adapters share
    that dict, so the scenario pays the routing cost once. If it's ``None``
    (the standalone CLI path), we route each trip here with the fastest
    free-flow search, loading turn restrictions from ``network_path``.

    Either way, when the network.xml carries an OSM ``<turn_restrictions>``
    block we pre-route with the same state-aware search the SUMO adapter uses
    and write the link sequence straight into MATSim's
    ``<route type="links">``. MATSim then drives that exact path instead of
    routing itself, so SUMO and MATSim run identical paths and the
    cross-engine travel-time comparison stays honest, both respecting real
    turn restrictions. Older bundles and synthetic networks have no such
    block, and there MATSim just routes on its own.
    """
    if end_link_mode not in ("route", "legacy"):
        raise ValueError(
            f"end_link_mode must be 'route' or 'legacy', got {end_link_mode!r}"
        )
    from pipeline.network.routing import (
        fastest_path_with_restrictions, free_flow_time_s,
    )
    from pipeline.network.turn_restrictions import (
        parse_turn_restrictions, build_forbidden_moves,
    )

    lines = []
    lines.append('<?xml version="1.0" ?>')
    # population_v6, the DTD that ships with MATSim 15. We used plans_v4
    # before V11.2, but its <route> only takes cost-optimisation `type`
    # values (dist|trav-time|num-nodes|num-intersects) and reads the text as
    # a node sequence, not a link sequence. Both of those fight V5 Phase 7's
    # whole point of feeding in a pre-routed link sequence. population_v6
    # takes `type="links" start_link="..." end_link=".."` directly, and
    # PopulationReaderMatsimV6 is in the same MATSim 15 JAR.
    lines.append('<!DOCTYPE population SYSTEM "http://www.matsim.org/files/dtd/population_v6.dtd">')
    lines.append('<population>')

    valid_links = [link for link in links if link["from"] != link["to"]]

    link_adjacency: Dict[str, List[str]] = {}
    for link in valid_links:
        link_adjacency.setdefault(link["from"], []).append(link["to"])

    # edge_lookup for the state-aware router: (from_node, to_node) -> object-with-id.
    edge_lookup: Dict[Tuple[str, str], _LinkRef] = {
        (link["from"], link["to"]): _LinkRef(link["id"])
        for link in valid_links
    }
    # Free-flow travel time per link, the router's cost (same formula and
    # floors as the shared canonical routes and the SUMO adapter).
    link_cost: Dict[str, float] = {
        link["id"]: free_flow_time_s(link["length"], link["speed"])
        for link in valid_links
    }

    # If the harness already computed the shared routes, skip the turn-restriction
    # setup. The flag tells the per-trip loop below which path to take.
    using_shared_routes = canonical_routes is not None
    forbidden_moves: dict = {}
    if not using_shared_routes:
        # Turn restrictions (V5+), when we were handed a network_path.
        restrictions = parse_turn_restrictions(network_path) if network_path else []
        if restrictions:
            outgoing_links_by_node: dict = {}
            for u, neighbors in link_adjacency.items():
                outgoing_links_by_node[u] = [
                    edge_lookup[(u, v)].id for v in neighbors
                    if (u, v) in edge_lookup
                ]
            forbidden_moves = build_forbidden_moves(restrictions, outgoing_links_by_node)
            logger.info(
                "[matsim] state-aware routing: %d turn restrictions, "
                "%d forbidden (via,from)→to entries",
                len(restrictions), len(forbidden_moves),
            )
    else:
        logger.info(
            "[matsim] using pre-routed canonical paths: %d trips",
            len(canonical_routes),
        )

    # Build the O(1) link-finding indices once. Before this, each of the
    # 200K trips ran two O(N) scans over ~1M links inside
    # find_link_for_origin/find_link_for_destination, which was ~64 h of the
    # 73 h MATSim cold-prep wall on chicago_200k. This is a single O(N) pass,
    # and then every per-trip lookup is O(1).
    link_indices = build_matsim_link_indices(valid_links, link_adjacency)
    logger.info(
        "[matsim] built link-finding indices: %d nodes with outgoing edges, "
        "%d origin-by-to keys, %d dest-by-from keys",
        len(link_indices["nodes_with_outgoing"]),
        len(link_indices["origin_links_by_to_first"]),
        len(link_indices["dest_links_by_from_first"]),
    )

    missing_link = 0
    restriction_fallbacks = 0
    pre_routed = 0
    n_processed = 0
    PROGRESS_EVERY = 10000  # Phase 12.3: surface routing-prep progress at WARNING
    with demand_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            trip_id = row.get("trip_id", "").strip()
            if trip_id not in feasible:
                continue

            origin = row.get("origin_node_id", "").strip()
            dest = row.get("destination_node_id", "").strip()
            depart_s = row.get("departure_time_s", "0").strip()
            mode = row.get("mode", "car").strip()

            try:
                depart_seconds = int(float(depart_s))
            except ValueError:
                depart_seconds = 0

            origin_link = find_link_for_origin(origin, link_indices)
            dest_link = find_link_for_destination(dest, link_indices)

            # Both endpoints are in the SCC, so there has to be a link for
            # each. If there somehow isn't, count it and move on rather than
            # hide it.
            if not origin_link or not dest_link:
                missing_link += 1
                continue

            # Pre-route when we have turn restrictions, or when the harness
            # handed us canonical routes, so MATSim drives the exact path.
            route_link_ids: Optional[List[str]] = None
            path_nodes: Optional[List[str]] = None
            if using_shared_routes:
                path_nodes = canonical_routes.get(trip_id) or None
            elif forbidden_moves:
                path_nodes = fastest_path_with_restrictions(
                    origin=origin, dest=dest,
                    adjacency=link_adjacency,
                    edge_lookup=edge_lookup,
                    forbidden_moves=forbidden_moves,
                    link_cost=link_cost,
                )
                if path_nodes is None:
                    restriction_fallbacks += 1
            if path_nodes is not None:
                route_link_ids = [
                    edge_lookup[(u, v)].id
                    for u, v in zip(path_nodes[:-1], path_nodes[1:])
                    if (u, v) in edge_lookup
                ]
                if route_link_ids:
                    pre_routed += 1

            end_time = seconds_to_time_string(depart_seconds)
            person_id = f"person_{trip_id}"

            lines.append(f'<person id="{person_id}">')
            lines.append('  <plan>')
            lines.append(f'    <activity type="h" link="{origin_link}" end_time="{end_time}"/>')
            if route_link_ids:
                # MATSim 15 / population_v6 wants the FULL link sequence in
                # the <route type="links"> text, start_link and end_link
                # included, not just the interior. Confirmed against MATSim's
                # own output_plans.xml.gz:
                #     <route type="links" start_link="A" end_link="Z">
                #         A B C D E ... X Y Z
                #     </route>
                # Yes, the first and last tokens repeat the start_link and
                # end_link attributes; that redundancy is just how MATSim
                # writes it. We learned this the hard way. Pre-V12 we emitted
                # only "B C D ... Y" (no A or Z), MATSim's mobsim saw a route
                # disjoint from where the agent actually stood, and it
                # rejected every transition. The log filled with
                # `DefaultTurnAcceptanceLogic` warnings ("Cannot move vehicle
                # person_t82 from link l1502 to link l28738") and
                # output_trips.csv.gz came out empty. Zero trips means zero
                # variance, so every MATSim cell scored R = 1.0000, which the
                # analyzer happily read as perfect determinism when it was
                # really no data at all. Found 2026-05-02 (Phase 12).
                #
                # The agent departs from the END of origin_link, so the start
                # link itself is not driven. With end_link_mode "route" the
                # trip ends on the route's last link, which MATSim drives in
                # full before arriving, so the driven links are exactly
                # route_link_ids, the same links SUMO drives. With "legacy"
                # the traversal is [origin_link, *route_link_ids, dest_link]
                # and dest_link (picked by lookup order, often the reverse of
                # the last route link) is driven as well. We de-dup in case
                # the route already landed on origin_link or dest_link (rare).
                if end_link_mode == "route":
                    dest_link = route_link_ids[-1]
                full_path = []
                if not route_link_ids or route_link_ids[0] != origin_link:
                    full_path.append(origin_link)
                full_path.extend(route_link_ids)
                if not full_path or full_path[-1] != dest_link:
                    full_path.append(dest_link)
                start = full_path[0]
                end = full_path[-1]
                full_link_seq = " ".join(full_path)
                lines.append(f'    <leg mode="{mode}">')
                lines.append(
                    f'      <route type="links" start_link="{start}" '
                    f'end_link="{end}">{full_link_seq}</route>'
                )
                lines.append(f'    </leg>')
            else:
                # No pre-route, so let MATSim do its own routing.
                lines.append(f'    <leg mode="{mode}"/>')
            lines.append(f'    <activity type="w" link="{dest_link}"/>')
            lines.append('  </plan>')
            lines.append('</person>')

            n_processed += 1
            if n_processed % PROGRESS_EVERY == 0:
                logger.warning(
                    "[matsim] routing prep: %d feasible trips routed", n_processed
                )

    if forbidden_moves:
        logger.info(
            "[matsim] %d trips pre-routed via the turn-restriction-aware search, "
            "%d had no restriction-respecting path "
            "(MATSim will route those itself).",
            pre_routed, restriction_fallbacks,
        )

    if missing_link:
        logger.error(
            "MATSim could not attach links for %d feasible trips — "
            "this contradicts the shared SCC filter.",
            missing_link,
        )

    lines.append('</population>')
    return "\n".join(lines)


def build_matsim_config_xml(
    config: MATSimConfig,
    network_file: str = "network.xml",
    plans_file: str = "plans.xml",
    vehicles_file: str = "vehicles.xml",
    output_dir: str = "./output",
    random_seed: int = 42
) -> str:
    """Build MATSim config.xml from a MATSimConfig."""
    start_time = seconds_to_time_string(config.start_time_s)
    end_time = seconds_to_time_string(config.end_time_s)

    # qsim params in their published order; config.qsim_params overrides a
    # value in place or appends a new param, so an empty dict reproduces the
    # v1 config byte for byte.
    qsim = {
        "startTime": start_time,
        "endTime": end_time,
        "flowCapacityFactor": str(config.flow_capacity_factor),
        "storageCapacityFactor": str(config.storage_capacity_factor),
        "numberOfThreads": "4",
        "mainMode": "car",
        "vehiclesSource": "modeVehicleTypesFromVehiclesData",
        "simStarttimeInterpretation": "onlyUseStarttime",
    }
    qsim.update({k: str(v) for k, v in config.qsim_params.items()})
    qsim_lines = "\n".join(
        f'        <param name="{k}" value="{v}"/>' for k, v in qsim.items()
    )

    # The strategy module. With the defaults (strategies None, memory 1, no
    # innovation cut-off) this is the published block byte for byte.
    strategy = [f'        <param name="maxAgentPlanMemorySize" value="{config.max_plan_memory}"/>']
    if config.innovation_off_fraction is not None:
        strategy.append(
            f'        <param name="fractionOfIterationsToDisableInnovation" value="{config.innovation_off_fraction}"/>'
        )
    for name, weight in (config.strategies or [("BestScore", 1.0)]):
        strategy += [
            '        <parameterset type="strategysettings">',
            f'            <param name="strategyName" value="{name}"/>',
            f'            <param name="weight" value="{float(weight)}"/>',
            '        </parameterset>',
        ]
    strategy_lines = "\n".join(strategy)

    return f'''<?xml version="1.0" ?>
<!DOCTYPE config SYSTEM "http://www.matsim.org/files/dtd/config_v2.dtd">
<config>
    <module name="global">
        <param name="randomSeed" value="{random_seed}"/>
        <param name="coordinateSystem" value="EPSG:4326"/>
        <param name="numberOfThreads" value="4"/>
    </module>
    
    <module name="network">
        <param name="inputNetworkFile" value="{network_file}"/>
    </module>
    
    <module name="vehicles">
        <param name="vehiclesFile" value="{vehicles_file}"/>
    </module>
    
    <module name="plans">
        <param name="inputPlansFile" value="{plans_file}"/>
        <param name="removingUnnecessaryPlanAttributes" value="true"/>
    </module>
    
    <module name="qsim">
{qsim_lines}
    </module>
    
    <module name="controler">
        <param name="outputDirectory" value="{output_dir}"/>
        <param name="firstIteration" value="0"/>
        <param name="lastIteration" value="{config.iterations}"/>
        <param name="writeEventsInterval" value="{config.write_interval}"/>
        <param name="writePlansInterval" value="{config.write_interval}"/>
        <param name="mobsim" value="qsim"/>
        <param name="overwriteFiles" value="deleteDirectoryIfExists"/>
    </module>
    
    <module name="planCalcScore">
        <parameterset type="scoringParameters">
            <param name="lateArrival" value="-18"/>
            <param name="earlyDeparture" value="-0"/>
            <param name="performing" value="6"/>
            <param name="waiting" value="-0"/>
            <param name="waitingPt" value="-2"/>
            
            <parameterset type="modeParams">
                <param name="mode" value="car"/>
                <param name="constant" value="0.0"/>
                <param name="marginalUtilityOfTraveling_util_hr" value="-6.0"/>
                <param name="monetaryDistanceRate" value="-0.0002"/>
            </parameterset>
            
            <parameterset type="activityParams">
                <param name="activityType" value="h"/>
                <param name="typicalDuration" value="12:00:00"/>
            </parameterset>
            
            <parameterset type="activityParams">
                <param name="activityType" value="w"/>
                <param name="typicalDuration" value="08:00:00"/>
                <param name="openingTime" value="06:00:00"/>
                <param name="closingTime" value="20:00:00"/>
            </parameterset>
        </parameterset>
    </module>
    
    <module name="strategy">
{strategy_lines}
    </module>
</config>
'''


def load_canonical_paths(scenario_root: Path) -> Dict[str, Path]:
    """Pull the canonical file paths out of manifest.xml."""
    manifest_path = scenario_root / "manifest.xml"
    if not manifest_path.exists():
        raise FileNotFoundError(f"manifest.xml not found at {manifest_path}")
    
    tree = ET.parse(manifest_path)
    root = tree.getroot()
    
    canonical_files = root.find("canonical_files")
    if canonical_files is None:
        raise ValueError("manifest.xml missing <canonical_files>")
    
    paths = {}
    for file_elem in canonical_files.findall("file"):
        file_type = file_elem.get("type")
        rel_path = file_elem.get("path")
        if file_type and rel_path:
            paths[file_type] = (scenario_root / rel_path).resolve()
    
    return paths


def prepare_matsim_inputs(
    scenario_path: str | Path,
    output_dir: str | Path,
    config: Optional[MATSimConfig] = None,
    random_seed: int = 42,
    canonical_routes: Optional[Dict[str, List[str]]] = None,
) -> Path:
    """Write the MATSim inputs for a scenario and return the config path.

    ``scenario_path`` is the canonical bundle, ``output_dir`` is where the
    generated files go, ``config`` and ``random_seed`` tune the run.

    ``canonical_routes`` is the optional shared routing output
    (``Dict[trip_id, List[node_id]]``). Pass it and build_matsim_plans_xml
    reads routes straight from it instead of running its own routing; leave it
    ``None`` and the plan builder routes for itself.
    """
    scenario_path = Path(scenario_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    if config is None:
        config = MATSimConfig()
    
    logger.info("Preparing MATSim inputs for: %s", scenario_path)
    
    # Load canonical files
    paths = load_canonical_paths(scenario_path)
    network_path = paths.get("network")
    demand_path = paths.get("demand")
    
    if not network_path or not network_path.exists():
        raise FileNotFoundError(f"Network file not found: {network_path}")
    if not demand_path or not demand_path.exists():
        raise FileNotFoundError(f"Demand file not found: {demand_path}")
    
    # The shared feasibility set: the trips every engine runs. MATSim only
    # does cars for now, so transit/bike/walk drop out here too.
    feasible, feas_report = _feasibility.feasible_trip_ids(
        network_path, demand_path, supported_modes={"car"},
    )
    _feasibility.log_report(feas_report, engine="matsim")
    _feasibility.write_feasibility_report(feas_report, output_dir / "feasibility_report.json")

    # Load and convert network
    logger.info("Converting network to MATSim format...")
    nodes, links = load_canonical_network(network_path)

    # MATSim's mobsim crashes on dangling links, so its network input has to
    # be the SCC. We prune to the same SCC the feasibility filter uses, which
    # keeps the trips and the emitted network consistent.
    nodes, links, _reachable = clean_network(nodes, links)

    network_xml = build_matsim_network_xml(
        nodes, links, capacity_tau_s=config.link_capacity_tau_s,
    )
    network_out = output_dir / "network.xml"
    network_out.write_text(network_xml, encoding="utf-8")
    logger.info("  Created: %s", network_out)

    # Demand to plans, feasible trips only, so the subset matches every
    # engine. We hand over `network_path` so the V5+ turn-restriction
    # pre-routing can run the same turn-restriction-aware fastest-path search
    # the SUMO adapter uses and the cross-engine paths line up. If the harness
    # already computed the shared routes, passing them in skips the inline
    # routing.
    logger.info("Converting demand to MATSim plans...")
    plans_xml = build_matsim_plans_xml(
        demand_path, links, feasible, network_path=network_path,
        canonical_routes=canonical_routes,
        end_link_mode=config.end_link_mode,
    )
    plans_out = output_dir / "plans.xml"
    plans_out.write_text(plans_xml, encoding="utf-8")
    logger.info("  Created: %s", plans_out)
    
    # Create vehicles definition
    logger.info("Creating MATSim vehicles definition...")
    vehicles_xml = build_matsim_vehicles_xml()
    vehicles_out = output_dir / "vehicles.xml"
    vehicles_out.write_text(vehicles_xml, encoding="utf-8")
    logger.info("  Created: %s", vehicles_out)
    
    # Create output directory for MATSim
    matsim_output = output_dir / "output"
    matsim_output.mkdir(exist_ok=True)
    
    # Create config
    logger.info("Creating MATSim config...")
    config_xml = build_matsim_config_xml(
        config,
        network_file="network.xml",
        plans_file="plans.xml",
        vehicles_file="vehicles.xml",
        output_dir="./output",
        random_seed=random_seed
    )
    config_out = output_dir / "config.xml"
    config_out.write_text(config_xml, encoding="utf-8")
    logger.info("  Created: %s", config_out)
    
    logger.info("MATSim inputs ready at: %s", output_dir)
    return config_out


def run_matsim(
    config_path: str | Path,
    timeout_s: int = 86400,
    java_heap_gb: int = 4
) -> Tuple[bool, float, Optional[str]]:
    """Run MATSim against a prepared config.

    ``config_path`` is the MATSim config, ``timeout_s`` caps the runtime, and
    ``java_heap_gb`` sizes the JVM heap. Returns
    (success, runtime_seconds, error_message).
    """
    import time
    
    config_path = Path(config_path).resolve()
    
    # Check Java
    java_ok, java_version = check_java_available()
    if not java_ok:
        return False, 0.0, f"Java not available: {java_version}"
    
    logger.info("Java version: %s", java_version)
    
    # Find MATSim JAR
    matsim_jar = find_matsim_jar()
    if matsim_jar is None:
        return False, 0.0, "MATSim JAR not found. Please install MATSim or set MATSIM_HOME"
    
    logger.info("Using MATSim: %s", matsim_jar)
    
    # Build classpath including all dependencies in libs/ folder
    matsim_dir = matsim_jar.parent
    libs_dir = matsim_dir / "libs"
    
    # List every JAR by hand. Classpath wildcards are flaky when the path has
    # spaces in it (and ours does, thanks to iCloud).
    classpath_parts = [str(matsim_jar)]
    if libs_dir.exists():
        for jar in libs_dir.glob("*.jar"):
            classpath_parts.append(str(jar))
    classpath = ":".join(classpath_parts)

    # MATSim 15+ entry point is RunMatsim, not the old Controler.
    cmd = [
        "java",
        f"-Xmx{java_heap_gb}g",
        "-cp", classpath,
        "org.matsim.run.RunMatsim",
        str(config_path)
    ]
    
    logger.debug("Running: %s", ' '.join(cmd))
    
    start_time = time.monotonic()
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_s,
            cwd=config_path.parent,
            check=False
        )
        elapsed = time.monotonic() - start_time
        
        if result.returncode == 0:
            return True, elapsed, None
        else:
            if result.returncode < 0:
                # Negative return codes are deaths-by-signal (SIGKILL from the
                # OOM killer, SIGSEGV, an operator's kill -9). Translate them
                # the way the SUMO paths do instead of reporting a bare
                # "Exit code -9".
                error = f"MATSim crashed with signal {-result.returncode}"
                if result.stderr:
                    error += f": {result.stderr[:300]}"
            else:
                error = result.stderr[:500] if result.stderr else f"Exit code {result.returncode}"
            return False, elapsed, error
            
    except subprocess.TimeoutExpired:
        elapsed = time.monotonic() - start_time
        return False, elapsed, f"Timeout after {timeout_s}s"
    except OSError as e:
        elapsed = time.monotonic() - start_time
        return False, elapsed, str(e)


def parse_matsim_output(output_dir: Path) -> dict:
    """Read MATSim's output dir and pull out travel-time stats.

    Returns a dict of stats, or an empty dict if there's nothing to read.
    """
    import gzip

    # Prefer the gzipped trips file, fall back to uncompressed.
    trips_file = output_dir / "output_trips.csv.gz"
    if not trips_file.exists():
        trips_file = output_dir / "output_trips.csv"
    
    if not trips_file.exists():
        logger.warning("No trips output found in %s", output_dir)
        return {}
    
    travel_times = []
    
    try:
        if trips_file.suffix == ".gz":
            f = gzip.open(trips_file, "rt", encoding="utf-8")
        else:
            f = open(trips_file, "r", encoding="utf-8")
        
        with f:
            reader = csv.DictReader(f, delimiter=";")
            for row in reader:
                # trav_time is in HH:MM:SS format
                trav_time_str = row.get("trav_time", "")
                if trav_time_str:
                    try:
                        parts = trav_time_str.split(":")
                        if len(parts) == 3:
                            h, m, s = int(parts[0]), int(parts[1]), int(parts[2])
                            travel_times.append(h * 3600 + m * 60 + s)
                    except ValueError:
                        pass
    except (OSError, csv.Error, KeyError) as e:
        logger.warning("Failed to parse MATSim output: %s", e)
        return {}
    
    if not travel_times:
        return {}
    
    import statistics
    travel_times_sorted = sorted(travel_times)
    p95_idx = int(len(travel_times_sorted) * 0.95)
    
    return {
        "trip_count": len(travel_times),
        "mean_travel_time_s": statistics.mean(travel_times),
        "median_travel_time_s": statistics.median(travel_times),
        "p95_travel_time_s": travel_times_sorted[p95_idx] if p95_idx < len(travel_times_sorted) else travel_times_sorted[-1],
        "min_travel_time_s": min(travel_times),
        "max_travel_time_s": max(travel_times),
    }


# CLI interface
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="MATSim Adapter")
    parser.add_argument("scenario", help="Path to canonical scenario bundle")
    parser.add_argument("output", help="Output directory")
    parser.add_argument("--iterations", type=int, default=0, help="MATSim iterations (0=single run)")
    parser.add_argument("--run", action="store_true", help="Also run the simulation")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    parser.add_argument("--heap", type=int, default=4, help="Java heap size in GB")
    
    args = parser.parse_args()
    
    # Check Java
    _java_ok, _java_version = check_java_available()
    if _java_ok:
        print(f"✓ Java available: {_java_version}")
    else:
        print("⚠ Java not found - MATSim requires Java 11+")
    
    # Check MATSim
    _matsim_jar = find_matsim_jar()
    if _matsim_jar:
        print(f"✓ MATSim found: {_matsim_jar}")
    else:
        print("⚠ MATSim JAR not found - set MATSIM_HOME or place matsim.jar in working directory")
    
    # Create config
    _config = MATSimConfig(iterations=args.iterations)
    
    # Prepare inputs
    print("\nPreparing MATSim inputs...")
    _config_path = prepare_matsim_inputs(args.scenario, args.output, _config, args.seed)
    print(f"✓ MATSim config: {_config_path}")
    
    # Optionally run
    if args.run:
        if not _java_ok:
            print("\n✗ Cannot run without Java")
        elif not _matsim_jar:
            print("\n✗ Cannot run without MATSim JAR")
        else:
            print("\nRunning MATSim...")
            _success, _runtime, _error = run_matsim(_config_path, java_heap_gb=args.heap)
            if _success:
                print(f"✓ Completed in {_runtime:.2f}s")
                
                # Parse output
                _output_dir = Path(args.output) / "output"
                stats = parse_matsim_output(_output_dir)
                if stats:
                    print("\nTravel Time Statistics:")
                    print(f"  Trips: {stats['trip_count']}")
                    print(f"  Mean: {stats['mean_travel_time_s']:.1f}s")
                    print(f"  P95: {stats['p95_travel_time_s']:.1f}s")
            else:
                print(f"✗ Failed: {_error}")

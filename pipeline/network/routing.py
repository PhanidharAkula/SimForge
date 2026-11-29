"""Fastest-route search over the canonical network.

Routes are the least free-flow travel time paths (sum of link length /
speed limit), the cost SUMO's router uses by default. Two searches, both
Dijkstra:

- ``fastest_path_with_restrictions`` honours OSM turn restrictions. Its
  search state is ``(node, link the vehicle arrived on)``, exactly like the
  legacy ``turn_restrictions.shortest_path_with_restrictions`` BFS, so a
  forbidden ``(via node, from link) -> to link`` move is never taken.
- ``fastest_path`` ignores restrictions; callers use it as the fallback when
  no restriction-respecting path exists, as they did with plain BFS.

Both are deterministic. The heap orders entries by (cost, insertion
counter); the counter follows the adjacency lists, which follow the order
of links in network.xml, and costs are summed in path order. The same
inputs therefore give the same path on every run and platform, and parallel
workers need no coordination.

The unweighted BFS functions stay in ``turn_restrictions`` and
``adapters.sumo.sumo_adapter`` for reproducing the v1 runs.
"""

from __future__ import annotations

import heapq
from typing import Dict, FrozenSet, List, Mapping, Optional, Tuple

# Same floors the SUMO adapter applies when it writes edges, so every caller
# computes the same cost for a link.
_MIN_LENGTH_M = 0.1
_MIN_SPEED_MPS = 0.1


def free_flow_time_s(length_m: float, speed_mps: float) -> float:
    """Free-flow traversal time of one link, in seconds."""
    return max(_MIN_LENGTH_M, length_m) / max(_MIN_SPEED_MPS, speed_mps)


def _link_id(edge_lookup, node: str, nxt: str) -> Optional[str]:
    link = edge_lookup.get((node, nxt))
    if link is None:
        return None
    return getattr(link, "id", None)


def fastest_path_with_restrictions(
    *,
    origin: str,
    dest: str,
    adjacency: Dict[str, List[str]],
    edge_lookup: Dict[Tuple[str, str], object],
    forbidden_moves: Dict[Tuple[str, str], FrozenSet[str]],
    link_cost: Mapping[str, float],
) -> Optional[List[str]]:
    """Least-cost path from ``origin`` to ``dest`` that obeys the turn restrictions.

    ``edge_lookup`` maps ``(from_node, to_node)`` to a link with an ``.id``;
    ``link_cost`` maps link id to its cost. ``forbidden_moves`` is the
    ``(via_node, from_link) -> frozenset(to_link)`` table from
    ``turn_restrictions.build_forbidden_moves``; the first move out of the
    origin is unrestricted. Returns the node ids from origin to dest
    inclusive, or None if dest can't be reached under the restrictions.
    """
    if origin == dest:
        return [origin]
    start = (origin, None)
    best: Dict[Tuple[str, Optional[str]], float] = {start: 0.0}
    parent: Dict[Tuple[str, Optional[str]], Tuple[str, Optional[str]]] = {}
    heap: List[Tuple[float, int, str, Optional[str]]] = [(0.0, 0, origin, None)]
    counter = 1
    while heap:
        cost, _, node, last = heapq.heappop(heap)
        state = (node, last)
        if cost > best[state]:
            continue
        if node == dest:
            path = [node]
            while state in parent:
                state = parent[state]
                path.append(state[0])
            path.reverse()
            return path
        banned = forbidden_moves.get((node, last), ()) if last is not None else ()
        for nxt in adjacency.get(node, []):
            lid = _link_id(edge_lookup, node, nxt)
            if lid is None or lid in banned:
                continue
            new_cost = cost + link_cost[lid]
            new_state = (nxt, lid)
            if new_cost < best.get(new_state, float("inf")):
                best[new_state] = new_cost
                parent[new_state] = state
                heapq.heappush(heap, (new_cost, counter, nxt, lid))
                counter += 1
    return None


def fastest_path(
    *,
    origin: str,
    dest: str,
    adjacency: Dict[str, List[str]],
    edge_lookup: Dict[Tuple[str, str], object],
    link_cost: Mapping[str, float],
) -> Optional[List[str]]:
    """Least-cost node path from ``origin`` to ``dest`` ignoring turn restrictions."""
    if origin == dest:
        return [origin]
    best: Dict[str, float] = {origin: 0.0}
    parent: Dict[str, str] = {}
    heap: List[Tuple[float, int, str]] = [(0.0, 0, origin)]
    counter = 1
    while heap:
        cost, _, node = heapq.heappop(heap)
        if cost > best[node]:
            continue
        if node == dest:
            path = [node]
            while node in parent:
                node = parent[node]
                path.append(node)
            path.reverse()
            return path
        for nxt in adjacency.get(node, []):
            lid = _link_id(edge_lookup, node, nxt)
            if lid is None:
                continue
            new_cost = cost + link_cost[lid]
            if new_cost < best.get(nxt, float("inf")):
                best[nxt] = new_cost
                parent[nxt] = node
                heapq.heappush(heap, (new_cost, counter, nxt))
                counter += 1
    return None

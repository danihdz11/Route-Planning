from __future__ import annotations

import math
import time
import weakref
from dataclasses import dataclass, field
from typing import Iterator

import networkx as nx
from pyproj import CRS

from src.utils.distances import euclidean, haversine

_CHECK_EVERY = 512


@dataclass
class SearchResult:
    algorithm: str
    path: list[int]
    cost: float
    nodes_expanded: int
    elapsed: float
    found: bool
    explored_order: list[int] | None = None
    timed_out: bool = False
    weight: str = "length"
    extra: dict = field(default_factory=dict)

    @property
    def num_nodes(self) -> int:
        return len(self.path)


class Deadline:
    __slots__ = ("end", "_count")

    def __init__(self, timeout: float | None, start: float):
        self.end = None if timeout is None else start + timeout
        self._count = 0

    def expired(self) -> bool:
        if self.end is None:
            return False
        self._count += 1
        if self._count % _CHECK_EVERY:
            return False
        return time.perf_counter() > self.end


def _min_weight(keydict: dict, weight: str) -> float:
    return min(data.get(weight, math.inf) for data in keydict.values())


def successors(G: nx.MultiDiGraph, u: int, weight: str) -> Iterator[tuple[int, float]]:
    for v, keydict in G.succ[u].items():
        yield v, _min_weight(keydict, weight)


def predecessors(G: nx.MultiDiGraph, u: int, weight: str) -> Iterator[tuple[int, float]]:
    for p, keydict in G.pred[u].items():
        yield p, _min_weight(keydict, weight)


def edge_cost(G: nx.MultiDiGraph, u: int, v: int, weight: str = "length") -> float:
    return _min_weight(G.succ[u][v], weight)


def path_cost(G: nx.MultiDiGraph, path: list[int], weight: str = "length") -> float:
    if not path:
        return math.inf
    return sum(edge_cost(G, u, v, weight) for u, v in zip(path, path[1:]))


def reconstruct_path(parents: dict, goal: int) -> list[int]:
    path = []
    node = goal
    while node is not None:
        path.append(node)
        node = parents[node]
    path.reverse()
    return path


_max_speed_cache: "weakref.WeakKeyDictionary[nx.MultiDiGraph, float]" = weakref.WeakKeyDictionary()
_projected_cache: "weakref.WeakKeyDictionary[nx.MultiDiGraph, bool]" = weakref.WeakKeyDictionary()


def _is_projected(G: nx.MultiDiGraph) -> bool:
    if G not in _projected_cache:
        crs = G.graph.get("crs")
        _projected_cache[G] = bool(crs) and CRS.from_user_input(crs).is_projected
    return _projected_cache[G]


def _max_speed_mps(G: nx.MultiDiGraph) -> float:
    if G not in _max_speed_cache:
        kph = max(d.get("speed_kph", 0) for _, _, d in G.edges(data=True))
        _max_speed_cache[G] = kph / 3.6
    return _max_speed_cache[G]


def make_heuristic(G: nx.MultiDiGraph, goal: int, weight: str = "length"):
    nodes = G.nodes
    gx, gy = nodes[goal]["x"], nodes[goal]["y"]
    if weight == "length":
        scale = 1.0
    elif weight == "travel_time":
        scale = 1.0 / _max_speed_mps(G)
    else:
        raise ValueError("La heurística solo está definida para weight='length' o 'travel_time'")

    if _is_projected(G):
        def h(n: int) -> float:
            d = nodes[n]
            return euclidean(d["x"], d["y"], gx, gy) * scale
    else:
        def h(n: int) -> float:
            d = nodes[n]
            return haversine(d["y"], d["x"], gy, gx) * scale
    return h


def make_result(
    algorithm: str,
    G: nx.MultiDiGraph,
    path: list[int],
    expanded: int,
    t0: float,
    weight: str,
    explored: list[int] | None = None,
    timed_out: bool = False,
    elapsed: float | None = None,
    **extra,
) -> SearchResult:
    if elapsed is None:
        elapsed = time.perf_counter() - t0
    return SearchResult(
        algorithm=algorithm,
        path=path,
        cost=path_cost(G, path, weight),
        nodes_expanded=expanded,
        elapsed=elapsed,
        found=bool(path),
        explored_order=explored,
        timed_out=timed_out,
        weight=weight,
        extra=extra,
    )

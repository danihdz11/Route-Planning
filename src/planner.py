from __future__ import annotations

import networkx as nx

from src.nearest import NearestNodeFinder
from src.search import ALGORITHMS, SearchResult
from src.search.base import path_cost

DEFAULT_ALGORITHM = "astar"

Location = int | tuple[float, float]


class RoutePlanner:
    def __init__(self, G: nx.MultiDiGraph, finder: NearestNodeFinder | None = None,
                 algorithm: str = DEFAULT_ALGORITHM, weight: str = "length"):
        self.G = G
        self.finder = finder
        self.algorithm = self._check(algorithm)
        self.weight = weight

    @staticmethod
    def _check(algorithm: str) -> str:
        if algorithm not in ALGORITHMS:
            raise ValueError(f"Algoritmo desconocido '{algorithm}'. Opciones: {list(ALGORITHMS)}")
        return algorithm

    def to_node(self, location: Location) -> int:
        if isinstance(location, tuple | list):
            if self.finder is None:
                raise ValueError("Para usar coordenadas (lat, lon) se necesita un NearestNodeFinder")
            lat, lon = location
            node, _ = self.finder.find(lat, lon)
            return node
        node = int(location)
        if node not in self.G:
            raise KeyError(f"El nodo {node} no está en el grafo")
        return node

    def route(self, origin: Location, destination: Location, algorithm: str | None = None,
              weight: str | None = None, **kwargs) -> SearchResult:
        fn = ALGORITHMS[self._check(algorithm or self.algorithm)]
        start, goal = self.to_node(origin), self.to_node(destination)
        return fn(self.G, start, goal, weight=weight or self.weight, **kwargs)

    def compare(self, origin: Location, destination: Location, algorithms=None,
                **kwargs) -> dict[str, SearchResult]:
        start, goal = self.to_node(origin), self.to_node(destination)
        return {name: self.route(start, goal, algorithm=name, **kwargs)
                for name in (algorithms or ALGORITHMS)}

    def path_coords(self, path: list[int], detailed: bool = True) -> list[tuple[float, float]]:
        return path_coords(self.G, path, detailed)

    def travel_time(self, path: list[int]) -> float:
        return path_cost(self.G, path, "travel_time") if len(path) > 1 else 0.0


def path_coords(G: nx.MultiDiGraph, path: list[int], detailed: bool = True) -> list[tuple[float, float]]:
    nodes = G.nodes
    if not path:
        return []
    coords = [(nodes[path[0]]["y"], nodes[path[0]]["x"])]
    for u, v in zip(path, path[1:]):
        data = min(G.succ[u][v].values(), key=lambda d: d.get("length", float("inf")))
        geom = data.get("geometry") if detailed else None
        if geom is not None:
            pts = [(lat, lon) for lon, lat in geom.coords]
            vy, vx = nodes[v]["y"], nodes[v]["x"]
            if (pts[0][0] - vy) ** 2 + (pts[0][1] - vx) ** 2 < (pts[-1][0] - vy) ** 2 + (pts[-1][1] - vx) ** 2:
                pts.reverse()
            coords.extend(pts[1:])
        else:
            coords.append((nodes[v]["y"], nodes[v]["x"]))
    return coords

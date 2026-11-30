"""Planeador de rutas: une el NearestNodeFinder (Componente 1) con los algoritmos de búsqueda."""

from __future__ import annotations

import networkx as nx

from src.nearest import NearestNodeFinder
from src.search import ALGORITHMS, SearchResult
from src.search.base import path_cost

# Elegido con los resultados del benchmark del Componente 2 (ver docs/decisiones_tecnicas.md #9).
DEFAULT_ALGORITHM = "astar"

Location = int | tuple[float, float]


class RoutePlanner:
    """Calcula rutas entre dos ubicaciones del grafo.

    G: grafo en lat/lon (load_graph()). finder: NearestNodeFinder, necesario solo si
    se le pasan coordenadas (lat, lon) en lugar de IDs de nodo.
    """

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
        """Convierte un ID de nodo o una tupla (lat, lon) en un ID de nodo del grafo."""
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
        """Ruta de `origin` a `destination` (IDs de nodo o (lat, lon)).

        algorithm: si no se da, se usa el del planeador. kwargs se pasan al algoritmo
        (timeout, record=True para guardar el orden de exploración, max_depth en IDDFS).
        """
        fn = ALGORITHMS[self._check(algorithm or self.algorithm)]
        start, goal = self.to_node(origin), self.to_node(destination)
        return fn(self.G, start, goal, weight=weight or self.weight, **kwargs)

    def compare(self, origin: Location, destination: Location, algorithms=None,
                **kwargs) -> dict[str, SearchResult]:
        """Corre varios algoritmos sobre la misma pareja (útil para la interfaz)."""
        start, goal = self.to_node(origin), self.to_node(destination)
        return {name: self.route(start, goal, algorithm=name, **kwargs)
                for name in (algorithms or ALGORITHMS)}

    def path_coords(self, path: list[int], detailed: bool = True) -> list[tuple[float, float]]:
        """Lista de (lat, lon) para dibujar la ruta (G debe estar en lat/lon).

        detailed=True sigue la forma real de cada calle (atributo 'geometry' de las
        aristas); detailed=False regresa solo las coordenadas de los nodos.
        """
        return path_coords(self.G, path, detailed)

    def travel_time(self, path: list[int]) -> float:
        """Tiempo estimado (s) de la ruta según el atributo 'travel_time' de las aristas."""
        return path_cost(self.G, path, "travel_time") if len(path) > 1 else 0.0


def path_coords(G: nx.MultiDiGraph, path: list[int], detailed: bool = True) -> list[tuple[float, float]]:
    """(lat, lon) de una ruta en un grafo lat/lon; con detailed=True sigue la geometría de las calles."""
    nodes = G.nodes
    if not path:
        return []
    coords = [(nodes[path[0]]["y"], nodes[path[0]]["x"])]
    for u, v in zip(path, path[1:]):
        data = min(G.succ[u][v].values(), key=lambda d: d.get("length", float("inf")))
        geom = data.get("geometry") if detailed else None
        if geom is not None:
            pts = [(lat, lon) for lon, lat in geom.coords]
            # La geometría puede estar guardada en sentido contrario.
            vy, vx = nodes[v]["y"], nodes[v]["x"]
            if (pts[0][0] - vy) ** 2 + (pts[0][1] - vx) ** 2 < (pts[-1][0] - vy) ** 2 + (pts[-1][1] - vx) ** 2:
                pts.reverse()
            coords.extend(pts[1:])
        else:
            coords.append((nodes[v]["y"], nodes[v]["x"]))
    return coords

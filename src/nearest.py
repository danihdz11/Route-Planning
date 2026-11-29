"""Búsqueda del nodo del grafo más cercano a una posición GPS (lat, lon)."""

import math
import time

import networkx as nx
import numpy as np

from src.coordinates import latlon_to_xy
from src.kdtree import KDTree

METHODS = ("kdtree", "brute", "brute_numpy")


class NearestNodeFinder:
    """Encuentra el nodo más cercano usando un árbol KD o búsqueda exhaustiva.

    Trabaja sobre el grafo proyectado (coordenadas en metros) para poder usar
    distancia euclidiana. El árbol KD se construye una sola vez en el constructor;
    su tiempo de construcción queda en `build_time` (segundos).
    """

    def __init__(self, G_proj: nx.MultiDiGraph):
        if "crs" not in G_proj.graph:
            raise ValueError("Se necesita el grafo proyectado (load_graph(projected=True))")
        self.crs = G_proj.graph["crs"]
        self.node_ids: list[int] = list(G_proj.nodes)
        self.points: list[tuple[float, float]] = [
            (G_proj.nodes[n]["x"], G_proj.nodes[n]["y"]) for n in self.node_ids
        ]
        self._points_np = np.asarray(self.points)

        start = time.perf_counter()
        self.tree = KDTree(self.points, self.node_ids)
        self.build_time = time.perf_counter() - start

    def find(self, lat: float, lon: float, method: str = "kdtree") -> tuple[int, float]:
        """Regresa (node_id, distancia_m) del nodo más cercano a (lat, lon).

        method: 'kdtree' (árbol KD), 'brute' (recorrido exhaustivo en Python puro)
        o 'brute_numpy' (exhaustivo vectorizado, sigue siendo O(n)).
        """
        x, y = latlon_to_xy(lat, lon, self.crs)
        return self.find_xy(x, y, method)

    def find_xy(self, x: float, y: float, method: str = "kdtree") -> tuple[int, float]:
        """Igual que `find`, pero recibe coordenadas ya proyectadas (metros)."""
        if method == "kdtree":
            return self.tree.nearest((x, y))
        if method == "brute":
            return self._brute(x, y)
        if method == "brute_numpy":
            return self._brute_numpy(x, y)
        raise ValueError(f"method debe ser uno de {METHODS}")

    def _brute(self, x: float, y: float) -> tuple[int, float]:
        best_i, best_d2 = -1, math.inf
        for i, (px, py) in enumerate(self.points):
            d2 = (px - x) ** 2 + (py - y) ** 2
            if d2 < best_d2:
                best_i, best_d2 = i, d2
        return self.node_ids[best_i], math.sqrt(best_d2)

    def _brute_numpy(self, x: float, y: float) -> tuple[int, float]:
        d2 = ((self._points_np - (x, y)) ** 2).sum(axis=1)
        i = int(d2.argmin())
        return self.node_ids[i], math.sqrt(d2[i])

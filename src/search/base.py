"""Estructuras y utilidades comunes a los 7 algoritmos de búsqueda.

Todas las búsquedas trabajan sobre el MultiDiGraph de OSMnx respetando el sentido
de las calles (`G.succ` hacia adelante, `G.pred` hacia atrás). Cuando hay varias
aristas entre dos nodos, se toma la de menor peso.
"""

from __future__ import annotations

import math
import time
import weakref
from dataclasses import dataclass, field
from typing import Iterator

import networkx as nx
from pyproj import CRS

from src.utils.distances import euclidean, haversine

# Cada cuántas iteraciones se revisa el reloj (revisarlo siempre es caro).
_CHECK_EVERY = 512


@dataclass
class SearchResult:
    """Resultado común de cualquier algoritmo de búsqueda."""

    algorithm: str
    path: list[int]              # IDs de nodo, de origen a destino ([] si no hay ruta)
    cost: float                  # metros (o segundos si weight='travel_time'); inf si no hay ruta
    nodes_expanded: int
    elapsed: float               # segundos
    found: bool
    explored_order: list[int] | None = None   # nodos en el orden en que se expandieron (opcional)
    timed_out: bool = False      # True si se alcanzó el tiempo límite sin encontrar ruta
    weight: str = "length"
    extra: dict = field(default_factory=dict)  # datos propios de cada algoritmo (p. ej. profundidad de IDDFS)

    @property
    def num_nodes(self) -> int:
        """Número de vértices en la ruta."""
        return len(self.path)


class Deadline:
    """Límite de tiempo opcional que se revisa cada `_CHECK_EVERY` llamadas."""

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
    """Peso mínimo entre las aristas paralelas de un MultiDiGraph."""
    return min(data.get(weight, math.inf) for data in keydict.values())


def successors(G: nx.MultiDiGraph, u: int, weight: str) -> Iterator[tuple[int, float]]:
    """(v, costo) para cada arista u -> v."""
    for v, keydict in G.succ[u].items():
        yield v, _min_weight(keydict, weight)


def predecessors(G: nx.MultiDiGraph, u: int, weight: str) -> Iterator[tuple[int, float]]:
    """(p, costo) para cada arista p -> u (para buscar hacia atrás)."""
    for p, keydict in G.pred[u].items():
        yield p, _min_weight(keydict, weight)


def edge_cost(G: nx.MultiDiGraph, u: int, v: int, weight: str = "length") -> float:
    """Costo de la arista u -> v (la menor si hay varias)."""
    return _min_weight(G.succ[u][v], weight)


def path_cost(G: nx.MultiDiGraph, path: list[int], weight: str = "length") -> float:
    """Suma de los costos de una ruta; inf si la ruta está vacía."""
    if not path:
        return math.inf
    return sum(edge_cost(G, u, v, weight) for u, v in zip(path, path[1:]))


def reconstruct_path(parents: dict, goal: int) -> list[int]:
    """Sigue los padres desde `goal` hasta el nodo cuyo padre es None."""
    path = []
    node = goal
    while node is not None:
        path.append(node)
        node = parents[node]
    path.reverse()
    return path


# --- Heurística ---------------------------------------------------------------

_max_speed_cache: "weakref.WeakKeyDictionary[nx.MultiDiGraph, float]" = weakref.WeakKeyDictionary()
_projected_cache: "weakref.WeakKeyDictionary[nx.MultiDiGraph, bool]" = weakref.WeakKeyDictionary()


def _is_projected(G: nx.MultiDiGraph) -> bool:
    if G not in _projected_cache:
        crs = G.graph.get("crs")
        _projected_cache[G] = bool(crs) and CRS.from_user_input(crs).is_projected
    return _projected_cache[G]


def _max_speed_mps(G: nx.MultiDiGraph) -> float:
    """Velocidad máxima (m/s) de todas las aristas; se calcula una vez por grafo."""
    if G not in _max_speed_cache:
        kph = max(d.get("speed_kph", 0) for _, _, d in G.edges(data=True))
        _max_speed_cache[G] = kph / 3.6
    return _max_speed_cache[G]


def make_heuristic(G: nx.MultiDiGraph, goal: int, weight: str = "length"):
    """h(n): distancia en línea recta de n a `goal`. Es admisible y consistente.

    - Grafo en lat/lon: haversine. Grafo proyectado: euclidiana.
    - Con weight='travel_time' se divide entre la velocidad máxima del grafo, para
      que siga sin sobreestimar el tiempo real.
    """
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


# --- Construcción del resultado ------------------------------------------------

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
    """Arma el SearchResult. El tiempo se toma antes de sumar el costo de la ruta,
    para que todos los algoritmos se midan igual (búsqueda + reconstrucción)."""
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

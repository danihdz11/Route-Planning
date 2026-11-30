"""A*: ordena la frontera por f(n) = g(n) + h(n).

h(n) es la distancia en línea recta al destino (ver `make_heuristic`). Como nunca
sobreestima la distancia por calle, A* encuentra la ruta óptima, igual que UCS, pero
expande muchos menos nodos porque prioriza los que van hacia el destino.
"""

import heapq
import math
import time

from src.search.base import (Deadline, SearchResult, make_heuristic, make_result,
                             reconstruct_path, successors)


def astar(G, start: int, goal: int, weight: str = "length", timeout: float | None = None,
          record: bool = False, **_) -> SearchResult:
    t0 = time.perf_counter()
    deadline = Deadline(timeout, t0)
    explored = [] if record else None
    h = make_heuristic(G, goal, weight)

    g = {start: 0.0}
    parents = {start: None}
    heap = [(h(start), 0.0, start)]
    expanded = 0
    while heap:
        if deadline.expired():
            return make_result("astar", G, [], expanded, t0, weight, explored, timed_out=True)
        _, gu, u = heapq.heappop(heap)
        if gu > g[u]:
            continue  # entrada vieja; ya hay un camino más corto a u
        expanded += 1
        if record:
            explored.append(u)
        if u == goal:
            return make_result("astar", G, reconstruct_path(parents, goal), expanded, t0, weight, explored)
        for v, c in successors(G, u, weight):
            nd = gu + c
            if nd < g.get(v, math.inf):
                g[v] = nd
                parents[v] = u
                heapq.heappush(heap, (nd + h(v), nd, v))
    return make_result("astar", G, [], expanded, t0, weight, explored)

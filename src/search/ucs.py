"""Búsqueda de costo uniforme (UCS / Dijkstra): óptima en metros (o segundos)."""

import heapq
import math
import time

from src.search.base import Deadline, SearchResult, make_result, reconstruct_path, successors


def ucs(G, start: int, goal: int, weight: str = "length", timeout: float | None = None,
        record: bool = False, **_) -> SearchResult:
    t0 = time.perf_counter()
    deadline = Deadline(timeout, t0)
    explored = [] if record else None

    g = {start: 0.0}
    parents = {start: None}
    closed = set()
    heap = [(0.0, start)]
    expanded = 0
    while heap:
        if deadline.expired():
            return make_result("ucs", G, [], expanded, t0, weight, explored, timed_out=True)
        d, u = heapq.heappop(heap)
        if u in closed:
            continue  # entrada vieja: ya se sacó con un costo menor
        closed.add(u)
        expanded += 1
        if record:
            explored.append(u)
        if u == goal:  # prueba de meta al sacar: así se garantiza optimalidad
            return make_result("ucs", G, reconstruct_path(parents, goal), expanded, t0, weight, explored)
        for v, c in successors(G, u, weight):
            nd = d + c
            if nd < g.get(v, math.inf):
                g[v] = nd
                parents[v] = u
                heapq.heappush(heap, (nd, v))
    return make_result("ucs", G, [], expanded, t0, weight, explored)

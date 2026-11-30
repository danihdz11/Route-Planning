"""Búsqueda primero el mejor (greedy best-first): ordena la frontera solo por h(n).

Es rápida porque se dirige al destino, pero no es óptima: ignora lo que ya recorrió.
"""

import heapq
import time

from src.search.base import Deadline, SearchResult, make_heuristic, make_result, reconstruct_path


def greedy(G, start: int, goal: int, weight: str = "length", timeout: float | None = None,
           record: bool = False, **_) -> SearchResult:
    t0 = time.perf_counter()
    deadline = Deadline(timeout, t0)
    explored = [] if record else None
    h = make_heuristic(G, goal, weight)

    parents = {start: None}
    closed = set()
    heap = [(h(start), start)]
    expanded = 0
    while heap:
        if deadline.expired():
            return make_result("greedy", G, [], expanded, t0, weight, explored, timed_out=True)
        _, u = heapq.heappop(heap)
        if u in closed:
            continue
        closed.add(u)
        expanded += 1
        if record:
            explored.append(u)
        if u == goal:
            return make_result("greedy", G, reconstruct_path(parents, goal), expanded, t0, weight, explored)
        for v in G.succ[u]:
            if v not in parents:
                parents[v] = u
                heapq.heappush(heap, (h(v), v))
    return make_result("greedy", G, [], expanded, t0, weight, explored)

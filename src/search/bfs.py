"""Búsqueda en amplitud (BFS): encuentra la ruta con menos aristas, no la más corta en metros."""

import time
from collections import deque

from src.search.base import Deadline, SearchResult, make_result, reconstruct_path


def bfs(G, start: int, goal: int, weight: str = "length", timeout: float | None = None,
        record: bool = False, **_) -> SearchResult:
    t0 = time.perf_counter()
    deadline = Deadline(timeout, t0)
    explored = [] if record else None
    if start == goal:
        return make_result("bfs", G, [start], 0, t0, weight, explored)

    parents = {start: None}
    frontier = deque([start])
    expanded = 0
    while frontier:
        if deadline.expired():
            return make_result("bfs", G, [], expanded, t0, weight, explored, timed_out=True)
        u = frontier.popleft()
        expanded += 1
        if record:
            explored.append(u)
        for v in G.succ[u]:
            if v not in parents:
                parents[v] = u
                # Prueba de meta al generar: en BFS no cambia la ruta y ahorra un nivel.
                if v == goal:
                    return make_result("bfs", G, reconstruct_path(parents, goal), expanded, t0, weight, explored)
                frontier.append(v)
    return make_result("bfs", G, [], expanded, t0, weight, explored)

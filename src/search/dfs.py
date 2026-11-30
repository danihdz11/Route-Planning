"""Búsqueda en profundidad (DFS) iterativa con pila y conjunto de visitados.

La versión recursiva rebasaría el límite de recursión de Python en un grafo de 18 mil nodos.
Encuentra *alguna* ruta, normalmente muy larga.
"""

import time

from src.search.base import Deadline, SearchResult, make_result, reconstruct_path


def dfs(G, start: int, goal: int, weight: str = "length", timeout: float | None = None,
        record: bool = False, **_) -> SearchResult:
    t0 = time.perf_counter()
    deadline = Deadline(timeout, t0)
    explored = [] if record else None

    parents = {start: None}
    visited = set()
    stack = [start]
    expanded = 0
    while stack:
        if deadline.expired():
            return make_result("dfs", G, [], expanded, t0, weight, explored, timed_out=True)
        u = stack.pop()
        if u in visited:
            continue
        visited.add(u)
        expanded += 1
        if record:
            explored.append(u)
        if u == goal:
            return make_result("dfs", G, reconstruct_path(parents, goal), expanded, t0, weight, explored)
        for v in G.succ[u]:
            if v not in visited:
                # Si v ya estaba en la pila, esta copia queda arriba y será la que se saque
                # primero, así que su padre correcto es el último que la metió.
                parents[v] = u
                stack.append(v)
    return make_result("dfs", G, [], expanded, t0, weight, explored)

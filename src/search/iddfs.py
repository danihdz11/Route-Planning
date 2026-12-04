import math
import time

from src.search.base import Deadline, SearchResult, make_result, reconstruct_path


def iddfs(G, start: int, goal: int, weight: str = "length", timeout: float | None = None,
          record: bool = False, max_depth: int | None = None, **_) -> SearchResult:
    t0 = time.perf_counter()
    deadline = Deadline(timeout, t0)
    expanded = 0
    limit = 0
    explored = None

    while max_depth is None or limit <= max_depth:
        explored = [] if record else None
        best_depth = {start: 0}
        parents = {start: None}
        stack = [(start, 0)]
        cutoff = False
        while stack:
            if deadline.expired():
                return make_result("iddfs", G, [], expanded, t0, weight, explored,
                                   timed_out=True, depth_limit=limit)
            u, d = stack.pop()
            if d != best_depth[u]:
                continue
            expanded += 1
            if record:
                explored.append(u)
            if u == goal:
                return make_result("iddfs", G, reconstruct_path(parents, goal), expanded, t0, weight,
                                   explored, depth_limit=limit)
            if d == limit:
                if G.succ[u]:
                    cutoff = True
                continue
            for v in G.succ[u]:
                if d + 1 < best_depth.get(v, math.inf):
                    best_depth[v] = d + 1
                    parents[v] = u
                    stack.append((v, d + 1))
        if not cutoff:
            break
        limit += 1

    return make_result("iddfs", G, [], expanded, t0, weight, explored, depth_limit=limit)

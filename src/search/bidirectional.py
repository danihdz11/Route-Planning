import heapq
import math
import time

from src.search.base import (Deadline, SearchResult, make_result, predecessors,
                             reconstruct_path, successors)


def bidirectional(G, start: int, goal: int, weight: str = "length", timeout: float | None = None,
                  record: bool = False, **_) -> SearchResult:
    t0 = time.perf_counter()
    deadline = Deadline(timeout, t0)
    explored = [] if record else None
    if start == goal:
        return make_result("bidirectional", G, [start], 0, t0, weight, explored)

    g = ({start: 0.0}, {goal: 0.0})
    parents = ({start: None}, {goal: None})
    closed = (set(), set())
    heaps = ([(0.0, start)], [(0.0, goal)])
    neighbors = (successors, predecessors)
    mu, meet = math.inf, None
    expanded = 0

    while heaps[0] and heaps[1]:
        if deadline.expired():
            return make_result("bidirectional", G, [], expanded, t0, weight, explored, timed_out=True)
        if heaps[0][0][0] + heaps[1][0][0] >= mu:
            break
        side = 0 if heaps[0][0][0] <= heaps[1][0][0] else 1
        other = 1 - side
        d, u = heapq.heappop(heaps[side])
        if u in closed[side]:
            continue
        closed[side].add(u)
        expanded += 1
        if record:
            explored.append(u)
        for v, c in neighbors[side](G, u, weight):
            nd = d + c
            if nd < g[side].get(v, math.inf):
                g[side][v] = nd
                parents[side][v] = u
                heapq.heappush(heaps[side], (nd, v))
            if v in g[other]:
                total = g[side][v] + g[other][v]
                if total < mu:
                    mu, meet = total, v

    if meet is None:
        return make_result("bidirectional", G, [], expanded, t0, weight, explored)
    forward = reconstruct_path(parents[0], meet)
    backward = reconstruct_path(parents[1], meet)[::-1]
    return make_result("bidirectional", G, forward + backward[1:], expanded, t0, weight, explored)

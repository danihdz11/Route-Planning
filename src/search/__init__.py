"""Los 7 algoritmos de búsqueda del Componente 2 (implementación propia).

Todos tienen la firma `fn(G, start, goal, weight="length", timeout=None, record=False)`
y regresan un `SearchResult`.
"""

from src.search.astar import astar
from src.search.base import SearchResult
from src.search.bfs import bfs
from src.search.bidirectional import bidirectional
from src.search.dfs import dfs
from src.search.greedy import greedy
from src.search.iddfs import iddfs
from src.search.ucs import ucs

ALGORITHMS = {
    "bfs": bfs,
    "dfs": dfs,
    "ucs": ucs,
    "iddfs": iddfs,
    "bidirectional": bidirectional,
    "greedy": greedy,
    "astar": astar,
}

ALGORITHM_NAMES = {
    "bfs": "BFS",
    "dfs": "DFS",
    "ucs": "UCS",
    "iddfs": "IDDFS",
    "bidirectional": "Bidireccional",
    "greedy": "Primero el mejor",
    "astar": "A*",
}

__all__ = ["ALGORITHMS", "ALGORITHM_NAMES", "SearchResult"]

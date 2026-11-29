"""Árbol KD de 2 dimensiones para búsqueda del vecino más cercano."""

import math

import numpy as np


class _Node:
    __slots__ = ("x", "y", "id", "axis", "left", "right")

    def __init__(self, x: float, y: float, id_: int, axis: int):
        self.x = x
        self.y = y
        self.id = id_
        self.axis = axis
        self.left: _Node | None = None
        self.right: _Node | None = None


class KDTree:
    """Árbol KD construido alternando los ejes x/y y usando la mediana como pivote.

    Construcción: O(n log n). Búsqueda del vecino más cercano: O(log n) en promedio.
    """

    def __init__(self, points, ids):
        pts = np.asarray(points, dtype=float)
        if pts.ndim != 2 or pts.shape[1] != 2:
            raise ValueError("points debe tener forma (n, 2)")
        if len(pts) != len(ids):
            raise ValueError("points e ids deben tener la misma longitud")
        self._pts = pts
        self._ids = list(ids)
        self.size = len(pts)
        self.last_visited = 0
        self.root = self._build(np.arange(self.size), depth=0)
        del self._pts, self._ids

    def _build(self, idx: np.ndarray, depth: int) -> _Node | None:
        if idx.size == 0:
            return None
        axis = depth % 2
        mid = idx.size // 2
        idx = idx[np.argpartition(self._pts[idx, axis], mid)]
        i = idx[mid]
        node = _Node(float(self._pts[i, 0]), float(self._pts[i, 1]), self._ids[i], axis)
        node.left = self._build(idx[:mid], depth + 1)
        node.right = self._build(idx[mid + 1:], depth + 1)
        return node

    def nearest(self, point: tuple[float, float]) -> tuple[int, float]:
        """Regresa (id, distancia) del punto más cercano a `point`.

        `last_visited` queda con el número de nodos del árbol que se revisaron.
        """
        if self.root is None:
            raise ValueError("El árbol está vacío")
        qx, qy = point
        best = [None, math.inf, 0]  # [id, distancia², nodos visitados]

        def search(node: _Node | None) -> None:
            if node is None:
                return
            best[2] += 1
            dx, dy = node.x - qx, node.y - qy
            d2 = dx * dx + dy * dy
            if d2 < best[1]:
                best[0], best[1] = node.id, d2
            diff = (qx - node.x) if node.axis == 0 else (qy - node.y)
            near, far = (node.left, node.right) if diff < 0 else (node.right, node.left)
            search(near)
            # Solo se explora el otro lado si el plano de corte está más cerca que el mejor actual.
            if diff * diff < best[1]:
                search(far)

        search(self.root)
        self.last_visited = best[2]
        return best[0], math.sqrt(best[1])

    def depth(self) -> int:
        """Altura del árbol (útil para el reporte)."""
        def h(node):
            return 0 if node is None else 1 + max(h(node.left), h(node.right))
        return h(self.root)

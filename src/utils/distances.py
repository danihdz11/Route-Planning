"""Distancias en línea recta, útiles como heurísticas y para clasificar parejas de nodos."""

import math

EARTH_RADIUS_M = 6_371_008.8


def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distancia del gran círculo en metros entre dos puntos (lat/lon en grados)."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = phi2 - phi1
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlmb / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def euclidean(x1: float, y1: float, x2: float, y2: float) -> float:
    """Distancia euclidiana en metros entre dos puntos en coordenadas proyectadas."""
    return math.hypot(x2 - x1, y2 - y1)


def node_haversine(G, u: int, v: int) -> float:
    """Distancia en línea recta (m) entre dos nodos de un grafo en lat/lon."""
    a, b = G.nodes[u], G.nodes[v]
    return haversine(a["y"], a["x"], b["y"], b["x"])


def node_euclidean(G_proj, u: int, v: int) -> float:
    """Distancia en línea recta (m) entre dos nodos de un grafo proyectado."""
    a, b = G_proj.nodes[u], G_proj.nodes[v]
    return euclidean(a["x"], a["y"], b["x"], b["y"])

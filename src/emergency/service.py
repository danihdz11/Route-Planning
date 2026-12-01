"""Servicio de emergencias: ubicación -> celda de Voronoi -> hospital -> ruta (A*)."""

from __future__ import annotations

import heapq
import math
import time

import geopandas as gpd
import networkx as nx
import shapely
from shapely.ops import unary_union

from src.coordinates import latlon_to_xy
from src.nearest import NearestNodeFinder
from src.planner import RoutePlanner
from src.search.base import successors

# Un punto fuera del área del mapa, pero a menos de esta distancia del borde, se acepta
# (se le asigna el hospital más cercano en línea recta). Más lejos se rechaza.
OUTSIDE_TOLERANCE_M = 500.0


class OutsideMapError(ValueError):
    """La ubicación está fuera del área cubierta por el mapa."""


class EmergencyService:
    """Encuentra el hospital que le corresponde a una ubicación y la ruta para llegar.

    G: grafo en lat/lon. finder: NearestNodeFinder (árbol KD). planner: RoutePlanner
    (A* por defecto). hospitals y voronoi: GeoDataFrames en el CRS proyectado del grafo
    (`load_hospitals` y `load_voronoi`).
    """

    def __init__(self, G: nx.MultiDiGraph, finder: NearestNodeFinder, planner: RoutePlanner,
                 hospitals: gpd.GeoDataFrame, voronoi: gpd.GeoDataFrame):
        self.G = G
        self.finder = finder
        self.planner = planner
        self.hospitals = hospitals.set_index("hospital_id", drop=False)
        self.voronoi = voronoi.reset_index(drop=True)
        self._sindex = self.voronoi.sindex          # índice espacial (árbol R) de las celdas
        self._area = unary_union(self.voronoi.geometry)
        self._hospital_nodes = {int(r.node_id): int(r.hospital_id) for r in self.hospitals.itertuples()}

    # --- Paso 1-3: ubicación -> celda -> hospital ------------------------------------

    def locate(self, lat: float, lon: float) -> dict:
        """Hospital asignado por la partición de Voronoi (sin calcular la ruta).

        Regresa {'hospital_id', 'x', 'y', 'inside_map', 'lookup_s'}.
        Lanza OutsideMapError si el punto está lejos del área del mapa.
        """
        t0 = time.perf_counter()
        x, y = latlon_to_xy(lat, lon, self.finder.crs)
        point = shapely.Point(x, y)
        idx = self._sindex.query(point, predicate="intersects")
        if len(idx):
            hid = int(self.voronoi.at[int(idx[0]), "hospital_id"])
            inside = True
        else:
            gap = self._area.distance(point)
            if gap > OUTSIDE_TOLERANCE_M:
                raise OutsideMapError(
                    f"La ubicación ({lat:.5f}, {lon:.5f}) está a {gap:,.0f} m del área del mapa")
            hid = self._ranked_by_line(x, y)[0]
            inside = False
        return {"hospital_id": hid, "x": x, "y": y, "inside_map": inside,
                "lookup_s": time.perf_counter() - t0}

    def _ranked_by_line(self, x: float, y: float) -> list[int]:
        """IDs de hospital ordenados por distancia en línea recta a (x, y)."""
        d = ((self.hospitals["x"] - x) ** 2 + (self.hospitals["y"] - y) ** 2)
        return [int(h) for h in d.sort_values().index]

    # --- Paso 4-5: ruta ----------------------------------------------------------------

    def nearest_hospital_route(self, lat: float, lon: float, algorithm: str | None = None,
                               **kwargs) -> dict:
        """Ruta al hospital de la celda de Voronoi donde cae (lat, lon).

        Regresa un diccionario con:
        - hospital: dict con los datos del hospital (name, lat, lon, node_id, ...).
        - result: SearchResult del planeador (A* por defecto).
        - coords: [(lat, lon), ...] de la ruta, siguiendo la forma de las calles.
        - distance_m, eta_s: longitud (m) y tiempo estimado (s) de la ruta.
        - origin_node, origin_snap_m: nodo de inicio y su distancia al punto dado.
        - inside_map: False si el punto cayó un poco fuera del mapa.
        - fallback: True si no hubo ruta al hospital de la celda y se usó el siguiente.
        - lookup_s: tiempo de la búsqueda de la celda (s).
        """
        loc = self.locate(lat, lon)
        origin, snap = self.finder.find_xy(loc["x"], loc["y"])

        # El hospital de la celda primero; si no hubiera ruta, el siguiente más cercano.
        candidates = [loc["hospital_id"]] + [h for h in self._ranked_by_line(loc["x"], loc["y"])
                                             if h != loc["hospital_id"]]
        for i, hid in enumerate(candidates):
            h = self.hospitals.loc[hid]
            result = self.planner.route(origin, int(h["node_id"]), algorithm=algorithm, **kwargs)
            if result.found:
                return {
                    "hospital": self._hospital_dict(hid),
                    "result": result,
                    "coords": self.planner.path_coords(result.path),
                    "distance_m": result.cost if result.weight == "length"
                    else self._length(result.path),
                    "eta_s": self.planner.travel_time(result.path),
                    "origin_node": origin,
                    "origin_snap_m": snap,
                    "inside_map": loc["inside_map"],
                    "fallback": i > 0,
                    "lookup_s": loc["lookup_s"],
                }
        raise RuntimeError("No se encontró ruta a ningún hospital")

    def _length(self, path: list[int]) -> float:
        from src.search.base import path_cost
        return path_cost(self.G, path, "length") if len(path) > 1 else 0.0

    def _hospital_dict(self, hid: int) -> dict:
        h = self.hospitals.loc[hid]
        return {k: (h[k].item() if hasattr(h[k], "item") else h[k])
                for k in ("hospital_id", "name", "tipo", "lat", "lon", "node_id", "node_dist_m")}

    # --- Comparación: hospital más cercano por calle -----------------------------------

    def nearest_by_network(self, lat: float, lon: float, weight: str = "length") -> dict:
        """Hospital realmente más cercano siguiendo las calles (para evaluar el Voronoi).

        Es una UCS (Dijkstra) propia desde el origen que se detiene en cuanto saca de la
        cola el nodo de cualquier hospital: ese es el más cercano por calle.
        Regresa {'hospital_id', 'cost', 'nodes_expanded'}.
        """
        x, y = latlon_to_xy(lat, lon, self.finder.crs)
        start, _ = self.finder.find_xy(x, y)
        dist = {start: 0.0}
        heap = [(0.0, start)]
        expanded = 0
        while heap:
            d, u = heapq.heappop(heap)
            if d > dist.get(u, math.inf):
                continue
            expanded += 1
            if u in self._hospital_nodes:
                return {"hospital_id": self._hospital_nodes[u], "cost": d, "nodes_expanded": expanded}
            for v, w in successors(self.G, u, weight):
                nd = d + w
                if nd < dist.get(v, math.inf):
                    dist[v] = nd
                    heapq.heappush(heap, (nd, v))
        raise RuntimeError("Ningún hospital es alcanzable desde esta ubicación")

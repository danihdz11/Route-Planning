"""Partición de Voronoi del mapa con los hospitales como semillas.

Todo se calcula en coordenadas proyectadas (metros), para que las celdas respeten la
distancia euclidiana real. Las celdas se recortan al contorno del área del grafo.
"""

from __future__ import annotations

import geopandas as gpd
import shapely
from shapely.geometry import MultiPoint, Polygon

from src import config
from src.nearest import NearestNodeFinder


def graph_boundary(finder: NearestNodeFinder) -> Polygon:
    """Contorno del área del mapa: casco convexo de los nodos proyectados del grafo."""
    return MultiPoint(finder.points).convex_hull


def build_voronoi(hospitals_proj: gpd.GeoDataFrame, boundary: Polygon) -> gpd.GeoDataFrame:
    """Una celda por hospital, recortada a `boundary`.

    Columnas: hospital_id, name, area_km2, geometry (polígono en el CRS de hospitals_proj).
    Cada celda contiene exactamente los puntos del mapa cuyo hospital más cercano en
    línea recta es el de esa celda.
    """
    seeds = MultiPoint(list(zip(hospitals_proj["x"], hospitals_proj["y"])))
    # El envelope debe cubrir todo el contorno para que ninguna celda quede abierta.
    raw = shapely.voronoi_polygons(seeds, extend_to=boundary.buffer(1000), ordered=True)
    cells = list(raw.geoms)

    rows = []
    for (_, h), cell in zip(hospitals_proj.iterrows(), cells):
        # `ordered=True` respeta el orden de las semillas; se verifica por seguridad.
        if not cell.contains(shapely.Point(h["x"], h["y"])):
            cell = next(c for c in cells if c.contains(shapely.Point(h["x"], h["y"])))
        clipped = cell.intersection(boundary)
        rows.append({
            "hospital_id": int(h["hospital_id"]),
            "name": h["name"],
            "area_km2": round(clipped.area / 1e6, 2),
            "geometry": clipped,
        })
    return gpd.GeoDataFrame(rows, geometry="geometry", crs=hospitals_proj.crs)


def save_voronoi(cells: gpd.GeoDataFrame) -> None:
    """Guarda las celdas en GeoJSON (lat/lon)."""
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    cells.to_crs("EPSG:4326").to_file(config.VORONOI_PATH, driver="GeoJSON")


def load_voronoi(hospitals_proj: gpd.GeoDataFrame, finder: NearestNodeFinder,
                 refresh: bool = False) -> gpd.GeoDataFrame:
    """Lee data/voronoi.geojson (en el CRS del grafo) o lo construye si no existe.

    Si el archivo no corresponde a los hospitales actuales (distinto número de celdas),
    se vuelve a construir.
    """
    path = config.VORONOI_PATH
    if path.exists() and not refresh:
        cells = gpd.read_file(path).to_crs(finder.crs)
        if sorted(cells["hospital_id"]) == sorted(hospitals_proj["hospital_id"]):
            return cells
    cells = build_voronoi(hospitals_proj, graph_boundary(finder))
    save_voronoi(cells)
    return cells

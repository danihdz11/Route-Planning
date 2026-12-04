from __future__ import annotations

import geopandas as gpd
import shapely
from shapely.geometry import MultiPoint, Polygon

from src import config
from src.nearest import NearestNodeFinder


def graph_boundary(finder: NearestNodeFinder) -> Polygon:
    return MultiPoint(finder.points).convex_hull


def build_voronoi(hospitals_proj: gpd.GeoDataFrame, boundary: Polygon) -> gpd.GeoDataFrame:
    seeds = MultiPoint(list(zip(hospitals_proj["x"], hospitals_proj["y"])))
    raw = shapely.voronoi_polygons(seeds, extend_to=boundary.buffer(1000), ordered=True)
    cells = list(raw.geoms)

    rows = []
    for (_, h), cell in zip(hospitals_proj.iterrows(), cells):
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
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    cells.to_crs("EPSG:4326").to_file(config.VORONOI_PATH, driver="GeoJSON")


def load_voronoi(hospitals_proj: gpd.GeoDataFrame, finder: NearestNodeFinder,
                 refresh: bool = False) -> gpd.GeoDataFrame:
    path = config.VORONOI_PATH
    if path.exists() and not refresh:
        cells = gpd.read_file(path).to_crs(finder.crs)
        if sorted(cells["hospital_id"]) == sorted(hospitals_proj["hospital_id"]):
            return cells
    cells = build_voronoi(hospitals_proj, graph_boundary(finder))
    save_voronoi(cells)
    return cells

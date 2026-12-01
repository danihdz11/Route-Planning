"""Descarga, limpieza y asociación de hospitales con su nodo más cercano del grafo.

Criterio (decisiones_tecnicas.md #10): se conservan los lugares que pueden atender
una emergencia:
- todo lo etiquetado como hospital en OSM (`amenity=hospital` o `healthcare=hospital`), y
- las unidades públicas de primer contacto etiquetadas como clínica: Centros de Salud,
  Cruz Verde / Cruz Roja, IMSS e ISSSTE.
Se descartan los que no tienen nombre, los marcados con `emergency=no` y los que
no atienden urgencias generales (spa, masaje, podología, fisioterapia, hospital
psiquiátrico). Los registros a menos
de MERGE_DIST_M entre sí se consideran el mismo lugar (OSM a veces tiene el edificio y
el terreno por separado, o un nodo y un polígono).
"""

from __future__ import annotations

import re

import geopandas as gpd
import networkx as nx
import osmnx as ox
import pandas as pd
from shapely.geometry import Point

from src import config
from src.coordinates import xy_to_latlon
from src.emergency.voronoi import graph_boundary
from src.nearest import NearestNodeFinder

OSM_TAGS = {"amenity": ["hospital", "clinic"], "healthcare": ["hospital", "clinic", "centre"]}
PUBLIC_UNITS = re.compile(r"centro de salud|cruz verde|cruz roja|imss|issste", re.IGNORECASE)
# No atienden urgencias generales (servicios no médicos o especialidades cerradas).
NOT_EMERGENCY = re.compile(r"spa|masaje|pod[oó]log|fisioterap|psiqui[aá]tric", re.IGNORECASE)
MERGE_DIST_M = 200.0
COLUMNS = ["hospital_id", "name", "tipo", "lat", "lon", "x", "y", "node_id", "node_dist_m", "osm_id"]


def download_facilities() -> gpd.GeoDataFrame:
    """Todos los lugares de salud de OSM en la misma zona que el grafo (sin filtrar)."""
    from src.graph_loader import with_overpass_fallback

    return with_overpass_fallback(
        ox.features_from_point, config.CENTER_POINT, tags=OSM_TAGS, dist=config.GRAPH_DIST
    )


def _col(gdf: gpd.GeoDataFrame, name: str) -> pd.Series:
    return gdf[name] if name in gdf.columns else pd.Series(None, index=gdf.index, dtype=object)


def clean_facilities(raw: gpd.GeoDataFrame, crs, boundary=None) -> gpd.GeoDataFrame:
    """Filtra, calcula centroides en coordenadas proyectadas y quita duplicados.

    crs: CRS proyectado del grafo. boundary: polígono (en ese CRS) del área del mapa;
    los lugares fuera de él se descartan.
    """
    df = raw.reset_index()
    name = _col(df, "name").fillna("").astype(str).str.strip()
    amenity, healthcare = _col(df, "amenity"), _col(df, "healthcare")
    emergency = _col(df, "emergency")

    is_hospital = (amenity == "hospital") | (healthcare == "hospital")
    is_public_unit = name.str.contains(PUBLIC_UNITS)
    keep = (name != "") & (is_hospital | is_public_unit)
    keep &= ~name.str.contains(NOT_EMERGENCY) & (emergency.fillna("") != "no")

    df = df[keep].copy()
    df["name"] = name[keep]
    df["tipo"] = ["hospital" if h else "unidad pública" for h in is_hospital[keep]]
    df["osm_id"] = df["element"].astype(str) + "/" + df["id"].astype(str)

    # Centroide en metros (el de lat/lon no es exacto y GeoPandas lo advierte).
    proj = gpd.GeoDataFrame(df, geometry="geometry", crs=raw.crs).to_crs(crs)
    proj["geometry"] = proj.geometry.centroid
    if boundary is not None:
        proj = proj[proj.within(boundary)]

    # Los polígonos primero: suelen ser el registro más completo del lugar.
    proj["_area_first"] = (proj["element"] != "node").astype(int)
    proj = proj.sort_values(["_area_first", "tipo"], ascending=[False, True])
    kept: list[int] = []
    for idx, row in proj.iterrows():
        same_name = any(proj.at[k, "name"] == row["name"] for k in kept)
        too_close = any(proj.at[k, "geometry"].distance(row.geometry) < MERGE_DIST_M for k in kept)
        if not (same_name or too_close):
            kept.append(idx)
    return proj.loc[kept, ["name", "tipo", "osm_id", "geometry"]].sort_values("name").reset_index(drop=True)


def attach_nodes(hospitals_proj: gpd.GeoDataFrame, G: nx.MultiDiGraph,
                 finder: NearestNodeFinder) -> gpd.GeoDataFrame:
    """Agrega x, y, lat, lon y el nodo más cercano (árbol KD del Componente 1)."""
    gdf = hospitals_proj.copy()
    gdf["x"], gdf["y"] = gdf.geometry.x, gdf.geometry.y
    gdf["lat"], gdf["lon"] = xy_to_latlon(gdf["x"].to_numpy(), gdf["y"].to_numpy(), finder.crs)
    nearest = [finder.find_xy(x, y) for x, y in zip(gdf["x"], gdf["y"])]
    gdf["node_id"] = [int(n) for n, _ in nearest]
    gdf["node_dist_m"] = [round(d, 1) for _, d in nearest]
    missing = [n for n in gdf["node_id"] if n not in G]
    if missing:
        raise ValueError(f"Nodos de hospital que no están en el grafo: {missing}")
    gdf.insert(0, "hospital_id", range(len(gdf)))
    return gdf[COLUMNS + ["geometry"]]


def load_hospitals(G: nx.MultiDiGraph, finder: NearestNodeFinder,
                   refresh: bool = False) -> gpd.GeoDataFrame:
    """Hospitales con columnas hospital_id, name, tipo, lat, lon, x, y, node_id, node_dist_m.

    La geometría (punto) está en el CRS proyectado del grafo. Se leen de
    data/hospitales.geojson; si no existe (o refresh=True) se descargan de OSM y se guardan.
    """
    path = config.HOSPITALS_PATH
    if path.exists() and not refresh:
        gdf = gpd.read_file(path)
        gdf["node_id"] = gdf["node_id"].astype("int64")
        return gdf.to_crs(finder.crs)[COLUMNS + ["geometry"]]

    raw = download_facilities()
    gdf = attach_nodes(clean_facilities(raw, finder.crs, graph_boundary(finder)), G, finder)
    save_hospitals(gdf)
    return gdf


def save_hospitals(gdf: gpd.GeoDataFrame) -> None:
    """Guarda en GeoJSON (lat/lon, como pide el estándar)."""
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    gdf.to_crs("EPSG:4326").to_file(config.HOSPITALS_PATH, driver="GeoJSON")


def hospital_point(row) -> Point:
    """Punto proyectado de un hospital (fila del GeoDataFrame)."""
    return Point(row["x"], row["y"])

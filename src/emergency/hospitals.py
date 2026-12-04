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
NOT_EMERGENCY = re.compile(r"spa|masaje|pod[oó]log|fisioterap|psiqui[aá]tric", re.IGNORECASE)
MERGE_DIST_M = 200.0
COLUMNS = ["hospital_id", "name", "tipo", "lat", "lon", "x", "y", "node_id", "node_dist_m", "osm_id"]


def download_facilities() -> gpd.GeoDataFrame:
    from src.graph_loader import with_overpass_fallback

    return with_overpass_fallback(
        ox.features_from_point, config.CENTER_POINT, tags=OSM_TAGS, dist=config.GRAPH_DIST
    )


def _col(gdf: gpd.GeoDataFrame, name: str) -> pd.Series:
    return gdf[name] if name in gdf.columns else pd.Series(None, index=gdf.index, dtype=object)


def clean_facilities(raw: gpd.GeoDataFrame, crs, boundary=None) -> gpd.GeoDataFrame:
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

    proj = gpd.GeoDataFrame(df, geometry="geometry", crs=raw.crs).to_crs(crs)
    proj["geometry"] = proj.geometry.centroid
    if boundary is not None:
        proj = proj[proj.within(boundary)]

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
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    gdf.to_crs("EPSG:4326").to_file(config.HOSPITALS_PATH, driver="GeoJSON")


def hospital_point(row) -> Point:
    return Point(row["x"], row["y"])

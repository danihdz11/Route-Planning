"""Configuración global del proyecto: zona del mapa y rutas de archivos."""

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
RESULTS_DIR = ROOT_DIR / "results"
CACHE_DIR = ROOT_DIR / "cache"

CENTER_NAME = "Tec de Monterrey campus Guadalajara, Zapopan, Jalisco, 45201, México"
CENTER_POINT = (20.7337478, -103.454085)  # (lat, lon) de ox.geocode(CENTER_NAME)
GRAPH_DIST = 8000  # metros desde el centro hacia cada lado (bounding box de 16 x 16 km)
NETWORK_TYPE = "drive"

GRAPH_PATH = DATA_DIR / "graph.graphml"
GRAPH_PROJ_PATH = DATA_DIR / "graph_proj.graphml"

COORDS_C1_PATH = DATA_DIR / "coordenadas_componente1.csv"
RESULTS_C1_DIR = RESULTS_DIR / "componente1"

# Componente 3 (servicio de emergencias)
HOSPITALS_PATH = DATA_DIR / "hospitales.geojson"
VORONOI_PATH = DATA_DIR / "voronoi.geojson"
RESULTS_C3_DIR = RESULTS_DIR / "componente3"

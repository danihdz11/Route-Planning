"""Descarga, preparación y carga del grafo de calles desde OpenStreetMap."""

import time
from functools import lru_cache

import networkx as nx
import osmnx as ox

from src import config

ox.settings.cache_folder = str(config.CACHE_DIR)
ox.settings.use_cache = True
# Si el servidor está saturado, OSMnx puede esperar indefinidamente un turno;
# es preferible fallar rápido y pasar al siguiente servidor espejo.
ox.settings.overpass_rate_limit = False
ox.settings.requests_timeout = 300

OVERPASS_MIRRORS = (
    "https://overpass-api.de/api",
    "https://maps.mail.ru/osm/tools/overpass/api",
    "https://overpass.kumi.systems/api",
)


def with_overpass_fallback(fn, *args, **kwargs):
    """Ejecuta una consulta de OSMnx probando varios servidores Overpass si alguno está saturado."""
    last_error = None
    for url in OVERPASS_MIRRORS:
        ox.settings.overpass_url = url
        try:
            return fn(*args, **kwargs)
        except Exception as e:  # noqa: BLE001 - OSMnx lanza distintos errores HTTP
            print(f"Falló {url}: {type(e).__name__}. Probando el siguiente servidor...")
            last_error = e
    raise RuntimeError("Ningún servidor Overpass respondió") from last_error


def download_graph() -> tuple[nx.MultiDiGraph, nx.MultiDiGraph]:
    """Descarga el grafo, lo prepara y guarda ambas versiones (lat/lon y proyectada) en data/.

    Se conserva solo la componente fuertemente conexa más grande para que exista
    una ruta entre cualquier par de nodos (el grafo es dirigido y el recorte del
    bounding box deja calles sin salida en los bordes).
    """
    G = with_overpass_fallback(
        ox.graph_from_point,
        config.CENTER_POINT,
        dist=config.GRAPH_DIST,
        network_type=config.NETWORK_TYPE,
    )
    G = ox.truncate.largest_component(G, strongly=True)
    G = ox.routing.add_edge_speeds(G)
    G = ox.routing.add_edge_travel_times(G)
    G_proj = ox.projection.project_graph(G)

    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    ox.save_graphml(G, config.GRAPH_PATH)
    ox.save_graphml(G_proj, config.GRAPH_PROJ_PATH)
    return G, G_proj


@lru_cache(maxsize=2)
def load_graph(projected: bool = False) -> nx.MultiDiGraph:
    """Carga el grafo desde data/ (lo descarga si no existe).

    projected=False: coordenadas lat/lon (EPSG:4326).
    projected=True: coordenadas planas en metros (UTM), CRS en G.graph["crs"].
    Las aristas incluyen 'length' (m), 'speed_kph' y 'travel_time' (s).
    """
    path = config.GRAPH_PROJ_PATH if projected else config.GRAPH_PATH
    if not path.exists():
        G, G_proj = download_graph()
        return G_proj if projected else G
    return ox.load_graphml(path)


def graph_summary(G: nx.MultiDiGraph) -> dict:
    """Estadísticas básicas del grafo para el reporte."""
    return {
        "nodos": G.number_of_nodes(),
        "aristas": G.number_of_edges(),
        "crs": str(G.graph.get("crs")),
    }


if __name__ == "__main__":
    import sys

    start = time.perf_counter()
    if "--forzar" in sys.argv or not (config.GRAPH_PATH.exists() and config.GRAPH_PROJ_PATH.exists()):
        ox.settings.log_console = True
        G, G_proj = download_graph()
        print(f"Grafo descargado y guardado en {time.perf_counter() - start:.1f} s")
    else:
        G, G_proj = load_graph(), load_graph(projected=True)
        print(f"Grafo cargado desde data/ en {time.perf_counter() - start:.1f} s "
              "(usa --forzar para volver a descargarlo)")
    print("Lat/lon:   ", graph_summary(G))
    print("Proyectado:", graph_summary(G_proj))

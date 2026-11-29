"""Geocodifica una lista de lugares candidatos para el Componente 1.

Uso: python -m experiments.geocode_lugares
Imprime nombre|lat|lon|dentro_del_mapa para elegir las 20 coordenadas de
data/coordenadas_componente1.csv.
"""

import time

import osmnx as ox

from src import config
from src.utils.distances import haversine

PLACES = [
    "Plaza Galerías Guadalajara, Zapopan",
    "Andares, Zapopan",
    "Estadio Akron, Zapopan",
    "Universidad Panamericana, Zapopan",
    "Bosque Los Colomos, Guadalajara",
    "Glorieta Minerva, Guadalajara",
    "Basílica de Zapopan",
    "Universidad Autónoma de Guadalajara, Zapopan",
    "Parque Metropolitano de Guadalajara, Zapopan",
    "Plaza Patria, Zapopan",
    "Centro Universitario de Ciencias Económico Administrativas, Zapopan",
    "Auditorio Telmex, Zapopan",
    "Estadio Tres de Marzo, Zapopan",
    "Valle Real, Zapopan",
    "Expo Guadalajara",
    "La Gran Plaza Fashion Mall, Guadalajara",
    "Plaza Pabellón, Zapopan",
    "Parque Ávila Camacho, Guadalajara",
    "Plaza del Sol, Zapopan",
    "Arena Guadalajara",
    "Ciudad Granja, Zapopan",
    "Universidad del Valle de Atemajac, Zapopan",
    "Plaza Ciudadela, Zapopan",
    "Midtown Jalisco, Guadalajara",
    "Puerta de Hierro, Zapopan",
    "Real Center, Zapopan",
    "Rancho Contento, Zapopan",
    "Colinas de San Javier, Guadalajara",
    "Plaza Las Fuentes, Zapopan",
    "Plaza Bonita, Zapopan",
    "Parque Metropolitano, Zapopan",
    "Conjunto Santander de Artes Escénicas, Zapopan",
    "Centro Universitario de Ciencias Biológicas y Agropecuarias, Zapopan",
    "Mercado del Mar, Zapopan",
    "Plaza Juan Pablo II, Zapopan",
    "Bosque Pedagógico del Agua, Zapopan",
]


def inside_bbox(lat: float, lon: float) -> bool:
    clat, clon = config.CENTER_POINT
    d = config.GRAPH_DIST
    return haversine(clat, clon, lat, clon) <= d and haversine(clat, clon, clat, lon) <= d


if __name__ == "__main__":
    for place in PLACES:
        try:
            lat, lon = ox.geocode(place)
            print(f"{place}|{lat:.6f}|{lon:.6f}|{inside_bbox(lat, lon)}")
        except Exception as e:  # noqa: BLE001
            print(f"{place}|ERROR|{type(e).__name__}")
        time.sleep(1)  # política de uso de Nominatim: máx. 1 petición por segundo

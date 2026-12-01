"""Componente 3: hospitales, partición de Voronoi y servicio de emergencias."""

from src.emergency.hospitals import load_hospitals
from src.emergency.service import EmergencyService
from src.emergency.voronoi import build_voronoi, graph_boundary, load_voronoi

__all__ = ["EmergencyService", "build_voronoi", "graph_boundary", "load_hospitals", "load_voronoi"]

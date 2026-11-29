# Arquitectura del proyecto

Este documento define la **estructura de carpetas** y las **interfaces** (contratos) entre fases. Si alguien necesita cambiar una interfaz, debe avisar al equipo y actualizar este archivo.

## Estructura de carpetas propuesta

```
Route-Planning/
├── README.md                    # Cómo instalar y correr todo
├── requirements.txt
├── .gitignore
├── docs/                        # Esta documentación
├── data/                        # Grafo y datos de entrada (generados/cacheados)
│   ├── graph.graphml
│   ├── coordenadas_componente1.csv
│   ├── parejas_componente2.csv
│   ├── hospitales.geojson
│   └── voronoi.geojson
├── src/
│   ├── __init__.py
│   ├── config.py                # Zona, radio, tipo de red, rutas de archivos   (Daniel)
│   ├── graph_loader.py          # Descarga/carga del grafo                      (Daniel)
│   ├── coordinates.py           # lat/lon <-> x/y proyectado                     (Daniel)
│   ├── kdtree.py                # Árbol KD propio                                (Daniel)
│   ├── nearest.py               # NearestNodeFinder (KD y fuerza bruta)          (Daniel)
│   ├── utils/
│   │   └── distances.py         # haversine, euclidiana                          (Daniel)
│   ├── search/                                                                  (Carlos)
│   │   ├── base.py              # SearchResult, helpers (reconstruir ruta, costo de arista)
│   │   ├── bfs.py
│   │   ├── dfs.py
│   │   ├── ucs.py
│   │   ├── iddfs.py
│   │   ├── bidirectional.py
│   │   ├── greedy.py
│   │   └── astar.py
│   ├── planner.py               # RoutePlanner                                   (Carlos)
│   ├── emergency/                                                               (Max)
│   │   ├── hospitals.py         # Descarga y limpieza de hospitales
│   │   ├── voronoi.py           # Partición de Voronoi recortada
│   │   └── service.py           # EmergencyService
│   └── ui/
│       └── app.py               # Interfaz Streamlit                             (Max)
├── experiments/
│   ├── componente1_benchmark.py                                                 (Daniel)
│   ├── componente2_benchmark.py                                                 (Carlos)
│   └── componente3_demo.py                                                      (Max)
├── results/
│   ├── componente1/
│   ├── componente2/
│   └── componente3/
└── tests/
    ├── test_nearest.py
    ├── test_search.py
    └── test_emergency.py
```

## Flujo de datos

```mermaid
flowchart TD
    OSM[OpenStreetMap] -->|OSMnx| GL[graph_loader]
    GL --> G[Grafo G lat/lon]
    GL --> GP[Grafo proyectado G_proj]
    GP --> NF[NearestNodeFinder<br/>árbol KD]
    G --> RP[RoutePlanner<br/>algoritmo por defecto]
    NF --> RP
    OSM -->|features hospitales| H[hospitals]
    H --> NF
    H --> V[voronoi]
    V --> ES[EmergencyService]
    RP --> ES
    NF --> ES
    ES --> UI[Interfaz Streamlit]
    RP --> UI
```

## Interfaces entre fases

Las firmas son una propuesta; lo importante es respetar las entradas y salidas.

### Fase 1 (Daniel)

```python
# src/graph_loader.py
def load_graph(projected: bool = False) -> nx.MultiDiGraph:
    """Carga el grafo desde data/graph.graphml; si no existe lo descarga y guarda.
    Las aristas incluyen 'length', 'speed_kph' y 'travel_time'."""

# src/coordinates.py
def latlon_to_xy(lat: float, lon: float, crs) -> tuple[float, float]: ...
def xy_to_latlon(x: float, y: float, crs) -> tuple[float, float]: ...

# src/kdtree.py
class KDTree:
    def __init__(self, points: list[tuple[float, float]], ids: list[int]): ...
    def nearest(self, point: tuple[float, float]) -> tuple[int, float]:
        """Regresa (id, distancia)."""

# src/nearest.py
class NearestNodeFinder:
    def __init__(self, G_proj: nx.MultiDiGraph): ...
    def find(self, lat: float, lon: float, method: str = "kdtree") -> tuple[int, float]:
        """method: 'kdtree' | 'brute'. Regresa (node_id, distancia_m)."""

# src/utils/distances.py
def haversine(lat1, lon1, lat2, lon2) -> float: ...   # metros
def euclidean(x1, y1, x2, y2) -> float: ...           # metros (coordenadas proyectadas)
```

### Fase 2 (Carlos)

```python
# src/search/base.py
@dataclass
class SearchResult:
    algorithm: str
    path: list[int]              # IDs de nodo, de origen a destino ([] si no hay ruta)
    cost: float                  # metros (o segundos si weight='travel_time')
    nodes_expanded: int
    elapsed: float               # segundos
    found: bool
    explored_order: list[int] | None = None   # opcional, para animaciones en la UI

# Firma común de los 7 algoritmos (src/search/*.py)
def algoritmo(G, start: int, goal: int, weight: str = "length", **kwargs) -> SearchResult: ...

ALGORITHMS: dict[str, Callable]   # {"bfs": bfs, "dfs": dfs, ..., "astar": astar}

# src/planner.py
class RoutePlanner:
    def __init__(self, G, finder: NearestNodeFinder, algorithm: str = "<por defecto>"): ...
    def route(self, origin, destination, algorithm: str | None = None) -> SearchResult:
        """origin/destination: node_id (int) o (lat, lon)."""
    def path_coords(self, path: list[int]) -> list[tuple[float, float]]:
        """Lista de (lat, lon) para dibujar la ruta."""
```

### Fase 3 (Max)

```python
# src/emergency/hospitals.py
def load_hospitals(G, finder) -> gpd.GeoDataFrame:
    """Columnas: name, lat, lon, x, y, node_id, geometry."""

# src/emergency/voronoi.py
def build_voronoi(hospitals_proj: gpd.GeoDataFrame, boundary) -> gpd.GeoDataFrame:
    """Columnas: hospital_id, name, geometry (polígono recortado)."""

# src/emergency/service.py
class EmergencyService:
    def __init__(self, G, finder, planner, hospitals, voronoi): ...
    def nearest_hospital_route(self, lat: float, lon: float) -> dict:
        """Regresa {'hospital': ..., 'result': SearchResult, 'coords': [...], 'eta_s': float}."""
```

## Notas técnicas generales

- El grafo de OSMnx es un `MultiDiGraph`: puede haber varias aristas entre dos nodos. Para el costo, usar la de menor `length`.
- Los IDs de nodo son enteros; al cargar desde GraphML, OSMnx los convierte bien, pero hay que verificarlo.
- Todas las distancias "en línea recta" del proyecto deben calcularse igual (ver [decisiones_tecnicas.md](decisiones_tecnicas.md)).

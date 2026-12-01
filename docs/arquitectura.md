# Arquitectura del proyecto

Este documento define la **estructura de carpetas** y las **interfaces** (contratos) entre fases. Si alguien necesita cambiar una interfaz, debe avisar al equipo y actualizar este archivo.

## Estructura de carpetas propuesta

```
Route-Planning/
├── README.md                    # Cómo instalar y correr todo
├── requirements.txt
├── pytest.ini
├── .gitignore
├── docs/                        # Esta documentación
│   └── reporte/                 # Secciones del reporte (componente1.md, componente2.md, ...)
├── cache/                       # Caché de OSMnx (no se sube a Git)
├── data/                        # Grafo y datos de entrada
│   ├── graph.graphml            # Grafo en lat/lon
│   ├── graph_proj.graphml       # Grafo proyectado (UTM 13N)
│   ├── coordenadas_componente1.csv
│   ├── parejas_componente2.csv  # 15 parejas del benchmark (Carlos)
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
│   ├── geocode_lugares.py       # Geocodifica candidatos para las 20 coordenadas  (Daniel)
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

### Fase 1 (Daniel) — implementada

```python
# src/graph_loader.py
def load_graph(projected: bool = False) -> nx.MultiDiGraph:
    """Carga el grafo desde data/ (lo descarga si no existe). Se cachea en memoria:
    llamarla varias veces no vuelve a leer el archivo.
    Las aristas incluyen 'length' (m), 'speed_kph' y 'travel_time' (s).
    Es la componente fuertemente conexa más grande: hay ruta entre cualquier par de nodos."""
def with_overpass_fallback(fn, *args, **kwargs):
    """Llama una función de OSMnx (p. ej. ox.features_from_point) probando varios servidores Overpass."""

# src/coordinates.py  (aceptan escalares o arreglos de NumPy)
def latlon_to_xy(lat, lon, crs) -> tuple[float, float]: ...
def xy_to_latlon(x, y, crs) -> tuple[float, float]: ...

# src/kdtree.py
class KDTree:
    def __init__(self, points, ids): ...
    def nearest(self, point: tuple[float, float]) -> tuple[int, float]:
        """Regresa (id, distancia). Deja en self.last_visited los nodos revisados."""

# src/nearest.py
class NearestNodeFinder:
    crs            # CRS del grafo proyectado (EPSG:32613)
    build_time     # segundos que tardó en construirse el árbol KD
    def __init__(self, G_proj: nx.MultiDiGraph): ...
    def find(self, lat: float, lon: float, method: str = "kdtree") -> tuple[int, float]:
        """method: 'kdtree' | 'brute' | 'brute_numpy'. Regresa (node_id, distancia_m)."""
    def find_xy(self, x: float, y: float, method: str = "kdtree") -> tuple[int, float]:
        """Igual que find, con coordenadas ya proyectadas (útil para centroides de hospitales)."""

# src/utils/distances.py
def haversine(lat1, lon1, lat2, lon2) -> float: ...   # metros
def euclidean(x1, y1, x2, y2) -> float: ...           # metros (coordenadas proyectadas)
def node_haversine(G, u, v) -> float: ...             # línea recta entre nodos de G (lat/lon)
def node_euclidean(G_proj, u, v) -> float: ...        # línea recta entre nodos de G_proj
```

Los IDs de nodo son los mismos en `G` y `G_proj`, así que un nodo encontrado con `NearestNodeFinder` (grafo proyectado) se puede usar directamente en `G`.

### Fase 2 (Carlos) — implementada

```python
# src/search/base.py
@dataclass
class SearchResult:
    algorithm: str
    path: list[int]              # IDs de nodo, de origen a destino ([] si no hay ruta)
    cost: float                  # metros (o segundos si weight='travel_time'); inf si no hay ruta
    nodes_expanded: int
    elapsed: float               # segundos
    found: bool
    explored_order: list[int] | None = None   # solo si se llama con record=True (animaciones en la UI)
    timed_out: bool = False      # se alcanzó `timeout` sin encontrar ruta
    weight: str = "length"
    extra: dict                  # p. ej. {'depth_limit': 99} en IDDFS
    num_nodes                    # propiedad: len(path)

# Firma común de los 7 algoritmos (src/search/*.py)
def algoritmo(G, start: int, goal: int, weight: str = "length",
              timeout: float | None = None, record: bool = False, **kwargs) -> SearchResult: ...
# iddfs acepta además max_depth.

# src/search/__init__.py
ALGORITHMS: dict[str, Callable]   # {"bfs", "dfs", "ucs", "iddfs", "bidirectional", "greedy", "astar"}
ALGORITHM_NAMES: dict[str, str]   # nombre legible en español para la interfaz ("astar" -> "A*")

# src/planner.py
DEFAULT_ALGORITHM = "astar"
class RoutePlanner:
    def __init__(self, G, finder: NearestNodeFinder | None = None,
                 algorithm: str = DEFAULT_ALGORITHM, weight: str = "length"): ...
        """G en lat/lon. finder solo es necesario si se pasan coordenadas."""
    def route(self, origin, destination, algorithm: str | None = None,
              weight: str | None = None, **kwargs) -> SearchResult:
        """origin/destination: node_id (int) o (lat, lon). kwargs: timeout, record, max_depth."""
    def compare(self, origin, destination, algorithms=None, **kwargs) -> dict[str, SearchResult]:
        """Corre varios algoritmos sobre la misma pareja (modo comparación de la interfaz)."""
    def to_node(self, location) -> int: ...
    def path_coords(self, path: list[int], detailed: bool = True) -> list[tuple[float, float]]:
        """(lat, lon) para dibujar la ruta; detailed=True sigue la geometría real de las calles."""
    def travel_time(self, path: list[int]) -> float:
        """Tiempo estimado (s) de la ruta según 'travel_time' (para el ETA de emergencias)."""
```

Ejemplo de uso (Max):

```python
G, G_proj = load_graph(), load_graph(projected=True)
planner = RoutePlanner(G, NearestNodeFinder(G_proj))          # A* por defecto
r = planner.route((20.6769, -103.4320), hospital_node_id)
coords, eta_s = planner.path_coords(r.path), planner.travel_time(r.path)
r = planner.route(a, b, algorithm="ucs", record=True)          # r.explored_order para animar
```

### Fase 3 (Max) — implementada

```python
# src/emergency/hospitals.py
def load_hospitals(G, finder, refresh: bool = False) -> gpd.GeoDataFrame:
    """Columnas: hospital_id, name, tipo, lat, lon, x, y, node_id, node_dist_m, osm_id, geometry
    (punto en el CRS proyectado). Lee data/hospitales.geojson; refresh=True vuelve a descargar de OSM."""

# src/emergency/voronoi.py
def graph_boundary(finder) -> Polygon:                     # casco convexo de los nodos (UTM)
def build_voronoi(hospitals_proj: gpd.GeoDataFrame, boundary) -> gpd.GeoDataFrame:
    """Columnas: hospital_id, name, area_km2, geometry (polígono recortado)."""
def load_voronoi(hospitals_proj, finder, refresh: bool = False) -> gpd.GeoDataFrame:
    """Lee data/voronoi.geojson o lo construye."""

# src/emergency/service.py
class EmergencyService:
    def __init__(self, G, finder, planner, hospitals, voronoi): ...
    def locate(self, lat, lon) -> dict:
        """Solo la celda: {'hospital_id', 'x', 'y', 'inside_map', 'lookup_s'}. OutsideMapError si está lejos del mapa."""
    def nearest_hospital_route(self, lat, lon, algorithm=None, **kwargs) -> dict:
        """{'hospital': dict, 'result': SearchResult, 'coords': [(lat, lon)], 'distance_m', 'eta_s',
        'origin_node', 'origin_snap_m', 'inside_map', 'fallback', 'lookup_s'}."""
    def nearest_by_network(self, lat, lon, weight='length') -> dict:
        """Hospital más cercano por calle (UCS propia multi-meta): {'hospital_id', 'cost', 'nodes_expanded'}."""

# src/ui/app.py  ->  streamlit run src/ui/app.py
```

## Notas técnicas generales

- El grafo de OSMnx es un `MultiDiGraph`: puede haber varias aristas entre dos nodos. Para el costo, usar la de menor `length` (`src.search.base.edge_cost` / `path_cost`).
- `load_graph()` regresa siempre **el mismo objeto** (está en caché). No modificar el grafo: lo comparten todos los módulos.
- Los IDs de nodo son enteros; al cargar desde GraphML, OSMnx los convierte bien, pero hay que verificarlo.
- Todas las distancias "en línea recta" del proyecto deben calcularse igual (ver [decisiones_tecnicas.md](decisiones_tecnicas.md)).

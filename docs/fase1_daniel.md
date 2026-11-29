# Fase 1 — Daniel: base del proyecto y Componente 1 (árbol KD)

**Objetivo:** dejar lista la infraestructura que usan todos (grafo, proyección, búsqueda del nodo más cercano) y resolver el Componente 1.

**Depende de:** nada; es la primera fase.
**Entrega a:** Carlos (Fase 2).

---

## 1. Setup del repositorio

- [ ] Crear la estructura de carpetas definida en [arquitectura.md](arquitectura.md).
- [ ] Crear `requirements.txt` con las dependencias de [entorno_y_convenciones.md](entorno_y_convenciones.md).
- [ ] Crear `.gitignore` (entorno virtual, `__pycache__`, `cache/` de OSMnx, archivos grandes).
- [ ] Actualizar el `README.md` raíz con instrucciones de instalación.

## 2. Elección de la zona y descarga del grafo

- [ ] Elegir ciudad/zona (ver propuesta en [decisiones_tecnicas.md](decisiones_tecnicas.md)). Requisito: debe haber parejas de nodos a más de 5000 m, así que se recomienda un radio de al menos 8–10 km.
- [ ] Descargar el grafo con `network_type='drive'`.
- [ ] Agregar velocidades y tiempos a las aristas. En OSMnx 2.x las funciones están en `ox.routing.add_edge_speeds` y `ox.routing.add_edge_travel_times` (en versiones viejas eran `ox.speed.*`, como en el ejemplo del profesor).
- [ ] Guardar el grafo en `data/graph.graphml` con `ox.save_graphml` para no descargarlo cada vez.
- [ ] Generar también la versión proyectada (`ox.projection.project_graph(G)`) y guardar su CRS.
- [ ] Implementar `src/graph_loader.py` con `load_graph()` que cargue desde disco y, si no existe el archivo, lo descargue.
- [ ] Anotar estadísticas del grafo (número de nodos, aristas, área) en el reporte.

## 3. Transformación lat/lon → coordenadas del grafo

- [ ] Investigar y documentar en el reporte:
  - Qué es un sistema de coordenadas geográficas (WGS84, EPSG:4326) y uno proyectado (UTM).
  - Por qué en un sistema plano se pueden usar distancias euclidianas.
  - Qué zona UTM le corresponde a la ciudad elegida (Guadalajara cae en UTM 13N, EPSG:32613).
- [ ] Implementar en `src/coordinates.py`:
  - `latlon_to_xy(lat, lon, crs)` usando `pyproj.Transformer` (ojo: `always_xy=True`, el orden es lon, lat).
  - `xy_to_latlon(x, y, crs)` (inversa, la necesita Max para dibujar en el mapa).
- [ ] Validar: proyectar un nodo del grafo original y comparar contra sus `x, y` en el grafo proyectado.

## 4. Árbol KD

- [ ] Implementar un **árbol KD propio** en `src/kdtree.py` (2 dimensiones):
  - Construcción recursiva alternando eje x/y y usando la mediana como pivote.
  - Búsqueda del vecino más cercano con poda (solo visitar la otra rama si la distancia al plano de corte es menor que la mejor distancia encontrada).
  - Cada punto guarda el ID del nodo de OSM.
- [ ] (Opcional, recomendado) Comparar contra `scipy.spatial.KDTree` para validar resultados y tiempos.
- [ ] **Medir el tiempo de construcción** con `time.perf_counter()`.

## 5. Búsqueda exhaustiva

- [ ] Implementar la búsqueda por fuerza bruta: recorrer todos los nodos y quedarse con el de menor distancia euclidiana.
- [ ] (Opcional) Versión vectorizada con NumPy, para mostrar que aunque sea más rápida sigue siendo O(n).

## 6. Clase `NearestNodeFinder` (entregable para Carlos y Max)

- [ ] En `src/nearest.py`, una clase que:
  - Recibe el grafo proyectado y construye el árbol KD una sola vez.
  - `find(lat, lon, method="kdtree")` devuelve `(node_id, distancia_m)`.
  - Soporta `method="brute"` para el benchmark.
- [ ] Pruebas en `tests/test_nearest.py`: KD y fuerza bruta deben dar el mismo nodo para las 20 coordenadas.

## 7. Experimento del Componente 1

- [ ] Elegir **20 coordenadas reales** dentro del mapa (universidades, plazas, parques, glorietas, etc.) y guardarlas en `data/coordenadas_componente1.csv` con nombre, lat y lon.
- [ ] Script `experiments/componente1_benchmark.py` que:
  - Mide el tiempo de construcción del árbol.
  - Para cada coordenada mide el tiempo con KD y con fuerza bruta (repetir cada búsqueda varias veces y promediar, porque los tiempos son de microsegundos).
  - Guarda los resultados en `results/componente1/tiempos.csv`.
  - Genera una gráfica de barras comparativa en `results/componente1/comparacion.png`.
  - Genera un mapa con las 20 coordenadas y su nodo más cercano.
- [ ] Escribir la sección del reporte: tabla de tiempos, *speedup* (fuerza bruta / KD), complejidad teórica (O(log n) promedio vs. O(n)) y respuesta a la pregunta "¿notas alguna diferencia importante?".

## 8. Utilidades compartidas

- [ ] `src/utils/distances.py` con `haversine(lat1, lon1, lat2, lon2)` y `euclidean(x1, y1, x2, y2)`. Carlos las usa para las heurísticas de A* y primero el mejor, y para clasificar parejas por distancia.

---

## Checklist de entrega a Carlos

Ver la sección "Daniel → Carlos" en [division_de_tareas.md](division_de_tareas.md).

# Registro de decisiones técnicas

Aquí se anotan las decisiones que afectan a todo el equipo. Cuando una decisión se tome, cambiar su estado a **Decidido** y llenar el campo de justificación.

| # | Decisión | Responsable | Estado |
|---|----------|-------------|--------|
| 1 | Ciudad / zona y radio del grafo | Daniel | **Decidido** |
| 2 | Tipo de red | Daniel | **Decidido** |
| 3 | Sistema de coordenadas proyectado | Daniel | **Decidido** |
| 4 | Árbol KD propio o de librería | Daniel | **Decidido** |
| 12 | Conectividad del grafo | Daniel | **Decidido** |
| 13 | Ubicación del entorno virtual | Daniel | **Decidido** |
| 5 | Métrica para clasificar parejas por distancia | Carlos | **Decidido** |
| 6 | SimpleAI o implementación propia | Carlos | **Decidido** |
| 7 | Peso de las aristas | Carlos | **Decidido** |
| 8 | Límite de tiempo para algoritmos lentos | Carlos | **Decidido** |
| 9 | Algoritmo por defecto del planeador | Carlos | **Decidido** |
| 14 | Variante de IDDFS y de búsqueda bidireccional | Carlos | **Decidido** |
| 10 | Qué cuenta como "hospital" | Max | **Decidido** |
| 11 | Librería de la interfaz | Max | **Decidido** |
| 15 | Cálculo y recorte del Voronoi | Max | **Decidido** |

---

## 1. Ciudad / zona y radio del grafo

- **Requisitos:** que haya parejas de nodos a más de 5000 m, suficientes hospitales (al menos 8–10) para un Voronoi interesante, y que el grafo no sea tan grande que los benchmarks tarden horas.
- **Decisión:** bounding box de 16 × 16 km (`dist=8000` m con `ox.graph_from_point`) centrado en el Tec de Monterrey campus Guadalajara, `CENTER_POINT = (20.7337478, -103.454085)`. Configurado en `src/config.py`.
- **Justificación:** cubre Zapopan y el poniente de Guadalajara (Andares, Minerva, Basílica de Zapopan, Galerías). Permite parejas de hasta ~20 km en diagonal y el grafo resultante (18,002 nodos) es manejable para algoritmos escritos en Python.

## 2. Tipo de red

- **Decisión:** `network_type='drive'` (el servicio de emergencias es en vehículo).

## 3. Sistema de coordenadas proyectado

- **Decisión:** UTM zona 13N (**EPSG:32613**), elegida automáticamente por `ox.projection.project_graph(G)`. Las conversiones están en `src/coordinates.py` (`latlon_to_xy`, `xy_to_latlon`) con `pyproj.Transformer` y `always_xy=True`.

## 4. Árbol KD

- **Decisión:** implementación propia (`src/kdtree.py`), validada contra `scipy.spatial.KDTree` y `ox.distance.nearest_nodes`; las tres dan el mismo nodo en las 20 coordenadas.

## 5. Métrica para clasificar parejas (≤1000 m, 1000–5000 m, >5000 m)

- **Decisión:** distancia en línea recta entre los dos nodos con **haversine** (`src.utils.distances.node_haversine`), sobre el grafo lat/lon. Es la misma función que usa la heurística, para que todo el proyecto mida igual. Las parejas se sortean con `random.Random(42)` y se asignan a su categoría (≤1000, 1000–5000, >5000 m) hasta tener 5 en cada una, sin repetir nodos. Están en `data/parejas_componente2.csv`. También se reporta la longitud real de la ruta, que llega a ser 3.6 veces la línea recta (pareja 4: 350 m contra 1,270 m).

## 6. SimpleAI o implementación propia

- **Decisión:** **implementación propia** de los 7 algoritmos (`src/search/`). No se usa SimpleAI ni ninguna función de rutas de NetworkX/OSMnx. NetworkX solo aparece en `tests/test_search.py` para verificar la optimalidad.
- **Justificación:** control total sobre lo que se mide (nodos expandidos, tiempo límite, orden de exploración para animar en la interfaz). Además, la búsqueda bidireccional en un grafo dirigido necesita recorrer `G.pred` hacia atrás, y con una implementación propia se evita el costo de envolver el grafo en las clases de SimpleAI.

## 7. Peso de las aristas

- **Decisión:** `length` (metros) en el benchmark y por defecto en el planeador. Todos los algoritmos y `RoutePlanner` aceptan `weight="travel_time"` (segundos). En ese caso la heurística se divide entre la velocidad máxima del grafo para seguir siendo admisible. `RoutePlanner.travel_time(path)` da el tiempo estimado de cualquier ruta.
- Entre aristas paralelas del `MultiDiGraph` se toma la de menor peso.

## 8. Límite de tiempo

- **Decisión:** 60 s por corrida (`timeout=60`). Si se excede, `SearchResult.timed_out=True` y se reporta como "no terminó".
- **Resultado:** ninguna de las 105 corridas llegó al límite. La más lenta fue IDDFS en la pareja 11 (≈3.4 s).

## 9. Algoritmo por defecto

- **Decisión:** **A\*** con heurística haversine (`DEFAULT_ALGORITHM = "astar"` en `src/planner.py`).
- **Justificación (datos en `results/componente2/`):**
  - Óptimo: dio la misma longitud que UCS y que la bidireccional en las 15 parejas, verificado contra `nx.shortest_path_length` en las pruebas.
  - Es el óptimo más rápido: en promedio 4.5× más rápido que UCS (hasta 15.7×) y expande 5.3× menos nodos. En parejas >5 km promedió 5.9 ms, contra 16.6 ms de la bidireccional y 20.8 ms de UCS.
  - Primero el mejor es más rápido (<0.25 ms), pero da rutas hasta 39% más largas. BFS e IDDFS dan rutas hasta 92% más largas. DFS, de 3 a 587 veces la óptima.

## 14. Variante de IDDFS y de búsqueda bidireccional

- **IDDFS:** cada iteración es una DFS limitada que guarda la menor profundidad con la que llegó a cada nodo, y solo lo vuelve a expandir si llega por un camino con menos aristas. Sin esto, en un grafo con tantos ciclos (manzanas) la DLS de árbol crece exponencialmente y no termina. Sigue siendo iterativa en profundidad (repite todo con límite 0, 1, 2, ...) y da la ruta con menos aristas, igual que BFS.
- **Bidireccional:** UCS bidireccional (Dijkstra bidireccional). Hacia adelante por `G.succ` y hacia atrás por `G.pred`; en cada paso se expande el lado con menor costo en el tope. Se detiene cuando `tope_adelante + tope_atrás ≥ μ`, la mejor unión encontrada. Es óptima, a diferencia de una BFS bidireccional.

## 10. Qué cuenta como "hospital"

- **Opciones:** solo `amenity=hospital`, o incluir también `amenity=clinic` y `healthcare=centre`. Más puntos hacen un Voronoi más fino, pero pueden incluir consultorios pequeños que no atienden emergencias.
- **Decisión:** hospitales **y** unidades públicas de primer contacto (`src/emergency/hospitals.py`):
  - Se incluye todo lo etiquetado `amenity=hospital` o `healthcare=hospital`, más las clínicas cuyo nombre es de una unidad pública: Centro de Salud, Cruz Verde / Cruz Roja, IMSS, ISSSTE.
  - Se excluye lo que no tiene nombre, lo marcado `emergency=no` y lo que no atiende urgencias generales (spa, masaje, podología, fisioterapia, psiquiátrico).
  - Duplicados: mismo nombre o a menos de 200 m (se conserva el polígono sobre el nodo).
  - Resultado: 40 registros de OSM → **20 lugares**, guardados en `data/hospitales.geojson`.
- **Justificación:** sin las unidades públicas, el norte y el poniente del mapa quedarían con 1 o 2 hospitales para más de 100 km². Las clínicas privadas pequeñas se dejaron fuera porque no hay forma de saber en OSM si atienden urgencias.

## 11. Librería de la interfaz

- **Decisión:** Streamlit + Folium (`streamlit-folium`), en `src/ui/app.py`. Se corre con `streamlit run src/ui/app.py`.
- **Justificación:** mapas interactivos de Leaflet en el navegador con poco código, captura de clics en el mapa y caché de recursos (`@st.cache_resource`) para cargar el grafo, el árbol KD y el Voronoi una sola vez. La animación de la búsqueda usa el plugin `TimestampedGeoJson` de Folium.

## 15. Cálculo y recorte del Voronoi

- **Decisión:** `shapely.voronoi_polygons(..., ordered=True)` sobre los centroides de los hospitales **en UTM 13N**, recortado al **casco convexo de los nodos del grafo**. La celda de un punto se busca con el índice espacial (árbol R) de GeoPandas (`sindex.query(..., predicate="intersects")`).
- **Casos borde:** un punto fuera del casco pero a ≤500 m se asigna al hospital más cercano en línea recta; más lejos lanza `OutsideMapError`. Si no hubiera ruta al hospital de la celda, se prueba el siguiente más cercano (no pasa en la práctica por la decisión #12).
- **Evaluación:** el hospital de la celda es el más cercano por calle en el 69% de 500 nodos al azar (ver `results/componente3/resumen.md`).

## 12. Conectividad del grafo

- **Decisión:** se conserva solo la **componente fuertemente conexa más grande** (`ox.truncate.largest_component(G, strongly=True)`).
- **Justificación:** el grafo es dirigido, y el recorte del área deja calles por las que se entra pero no se sale (o al revés). Así, **cualquier par de nodos tiene ruta**: Carlos no necesita descartar parejas y el servicio de emergencias de Max siempre encuentra ruta. Se quitaron 507 de 18,509 nodos (2.7%).

## 13. Ubicación del entorno virtual

- **Decisión:** el entorno virtual va **fuera del repo**, en `%USERPROFILE%\.venvs\route-planning`.
- **Justificación:** la ruta del repo dentro de OneDrive es tan larga que `pip` falla por el límite de 260 caracteres de Windows (`WinError 206`). Además, OneDrive intentaría sincronizar miles de archivos del entorno.

## Nota: servidores de Overpass

El servidor público `overpass-api.de` a veces está saturado (error 502). `src/graph_loader.py` prueba automáticamente servidores espejo (`maps.mail.ru`, `overpass.kumi.systems`). El grafo ya está guardado en `data/`, así que normalmente no hace falta volver a descargarlo. Max probablemente use la misma función (`with_overpass_fallback`) para descargar los hospitales.

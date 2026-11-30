# Componente 2 — Planeador de rutas

**Responsable:** Carlos

Las tablas completas, generadas automáticamente, están en [`results/componente2/resumen.md`](../../results/componente2/resumen.md) y los datos crudos de las 105 corridas en [`results/componente2/resultados.csv`](../../results/componente2/resultados.csv). Para reproducir: `python -m experiments.componente2_benchmark`. La versión para entregar (sin código) es la sección 3 de [`reporte_final/reporte.md`](../../reporte_final/reporte.md).

## 1. Implementación

Implementación propia en `src/search/`, un archivo por algoritmo, todos con la firma
`fn(G, start, goal, weight="length", timeout=None, record=False) -> SearchResult`.

| Algoritmo | Estructura | Prueba de meta | Óptimo en metros | Notas |
|---|---|---|---|---|
| BFS | `deque` (FIFO) | al generar | No (mínimo de aristas) | |
| DFS | pila (lista) | al sacar | No | Iterativo; la versión recursiva rebasaría el límite de recursión |
| UCS | `heapq` por g(n) | al sacar | Sí | Dijkstra con borrado perezoso |
| IDDFS | pila de (nodo, profundidad) | al sacar | No (mínimo de aristas) | Memoria de profundidad mínima por iteración (ver decisión #14) |
| Bidireccional | dos `heapq` | condición `tope_f + tope_b ≥ μ` | Sí | Adelante por `G.succ`, atrás por `G.pred` |
| Primero el mejor | `heapq` por h(n) | al sacar | No | |
| A\* | `heapq` por g(n) + h(n) | al sacar | Sí | Reabre nodos si encuentra un g menor (seguro aunque h no fuera consistente) |

Detalles comunes (`src/search/base.py`):

- **Multigrafo:** entre aristas paralelas se usa la de menor peso (`edge_cost`).
- **Heurística:** haversine al destino (euclidiana si el grafo está proyectado). Con `weight="travel_time"` se divide entre la velocidad máxima del grafo, para que siga siendo admisible.
- **Medición:** `time.perf_counter()` desde el inicio de la búsqueda hasta reconstruir la ruta. La suma del costo se hace fuera del tiempo, igual para todos los algoritmos.
- **Tiempo límite:** el reloj se revisa cada 512 iteraciones. Si se excede, `timed_out=True`.
- **`record=True`:** guarda `explored_order` (nodos en orden de expansión), para animar la búsqueda en la interfaz.

`src/planner.py` contiene `RoutePlanner`, que acepta IDs de nodo o `(lat, lon)` (con `NearestNodeFinder`). Usa A\* por defecto y además ofrece `compare`, `path_coords` (sigue la geometría de las calles) y `travel_time` (ETA).

## 2. Validación (`tests/test_search.py`, 32 pruebas)

- Grafo de 6 nodos hecho a mano, con una arista paralela, una ruta con menos aristas pero más larga y una calle de un solo sentido sin regreso. Se comprueba que:
  - UCS, bidireccional y A\* dan la ruta de 3 m.
  - BFS e IDDFS dan la de menos aristas.
  - Todos regresan `found=False` contra el sentido de la calle.
  - Todos manejan bien que el origen sea igual al destino.
- En el grafo real, 5 parejas al azar: el costo de UCS, bidireccional y A\* es igual a `nx.shortest_path_length` (con `length` y con `travel_time` para A\*). NetworkX solo se usa en las pruebas.
- BFS e IDDFS dan el mismo número de aristas que la BFS de NetworkX.
- `RoutePlanner` funciona con coordenadas y con IDs de nodo.

## 3. Resultados

Equipo: Apple M5, macOS, Python 3.11.15. Es distinto al del Componente 1, así que los tiempos no son comparables entre componentes. Las corridas de menos de 1 s se repitieron 5 veces y se tomó la más rápida. Ninguna corrida llegó al límite de 60 s.

| Algoritmo | Tiempo promedio >5 km | Nodos expandidos >5 km | Ruta / óptima (peor caso) |
|---|---|---|---|
| BFS | 3.0 ms | 9,831 | 1.92 |
| DFS | 3.1 ms | 8,737 | 587 |
| UCS | 20.8 ms | 10,843 | 1.00 |
| IDDFS | 1,061 ms | 3,038,038 | 1.92 |
| Bidireccional | 16.6 ms | 7,908 | 1.00 |
| Primero el mejor | 0.16 ms | 169 | 1.39 |
| **A\*** | **5.9 ms** | **2,507** | **1.00** |

- A\* contra UCS: 4.5× más rápido en promedio (de 1.9× a 15.7×) y 5.3× menos nodos expandidos.
- Bidireccional contra UCS: 1.9× más rápida en promedio.

Gráficas: [`tiempos.png`](../../results/componente2/tiempos.png), [`nodos_expandidos.png`](../../results/componente2/nodos_expandidos.png), [`costo_vs_optimo.png`](../../results/componente2/costo_vs_optimo.png), [`mapa_rutas.png`](../../results/componente2/mapa_rutas.png) (mapa interactivo con capas por algoritmo: [`mapa_rutas.html`](../../results/componente2/mapa_rutas.html)).

## 4. Decisión

**A\*** es el algoritmo por defecto: es óptimo y el más rápido de los óptimos, y su ventaja crece con la distancia. Justificación completa en [decisiones_tecnicas.md](../decisiones_tecnicas.md) #9 y en la sección 3 del reporte final.

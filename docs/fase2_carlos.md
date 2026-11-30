# Fase 2 — Carlos: Componente 2 (planeador de rutas)

**Objetivo:** implementar y comparar 7 algoritmos de búsqueda sobre el grafo real, y entregar un planeador de rutas con el mejor algoritmo por defecto.

**Depende de:** Daniel (grafo cargado, `NearestNodeFinder`, funciones de distancia).
**Entrega a:** Max (Fase 3).

> **Estado: completada.** Resultados en [`results/componente2/`](../results/componente2/resumen.md), nota técnica en [`docs/reporte/componente2.md`](reporte/componente2.md) y sección 3 del [reporte final](../reporte_final/reporte.md). Algoritmo por defecto: **A\*** (ver [decisiones_tecnicas.md](decisiones_tecnicas.md) #9).

> **Restricción del profesor:** solo se permite **SimpleAI** o **implementación propia**. No usar `nx.shortest_path`, `ox.shortest_path`, `nx.astar_path`, etc.

---

## 1. Diseño común

- [x] Decidir entre SimpleAI o implementación propia (anotarlo en [decisiones_tecnicas.md](decisiones_tecnicas.md)). Se recomienda la **implementación propia**: da control total para contar nodos expandidos, poner límites de tiempo y hacer la búsqueda bidireccional sobre un grafo dirigido.
- [x] Definir la dataclass `SearchResult` en `src/search/base.py` (ver [arquitectura.md](arquitectura.md)) con: ruta, costo en metros, nodos expandidos, tiempo, algoritmo y si encontró solución.
- [x] Todas las funciones con la misma firma: `algoritmo(G, start, goal, **kwargs) -> SearchResult`.
- [x] Costo de arista: atributo `length` (metros). Opcional: permitir `weight="travel_time"`.
- [x] Ojo con los **multigrafos**: entre dos nodos puede haber varias aristas; tomar la de menor peso.
- [x] Generar sucesores con `G.successors(n)` (respetar el sentido de las calles).

## 2. Algoritmos

Cada uno en su archivo dentro de `src/search/`:

- [x] **BFS** (`bfs.py`): cola FIFO; encuentra la ruta con menos aristas, no la más corta en metros.
- [x] **DFS** (`dfs.py`): implementación **iterativa** con pila (la recursiva revienta el límite de recursión de Python en grafos grandes) y conjunto de visitados.
- [x] **UCS** (`ucs.py`): cola de prioridad con `heapq` por costo acumulado; es óptimo.
- [x] **IDDFS** (`iddfs.py`): DFS con límite de profundidad creciente. En grafos grandes puede tardar muchísimo, así que hay que agregar `max_depth` y/o `timeout` y reportar si no terminó.
- [x] **Bidireccional** (`bidirectional.py`): búsqueda hacia adelante desde el origen con `successors` y hacia atrás desde el destino con `predecessors` (porque el grafo es dirigido). Puede ser BFS o UCS bidireccional; documentar cuál. Condición de paro correcta y reconstrucción de la ruta uniendo ambas mitades.
- [x] **Primero el mejor / Greedy** (`greedy.py`): cola de prioridad por heurística h(n) únicamente.
- [x] **A\*** (`astar.py`): prioridad f(n) = g(n) + h(n). Heurística: distancia en línea recta (haversine o euclidiana proyectada), que es **admisible** porque nunca sobreestima la distancia por calle.
- [x] Pruebas en `tests/test_search.py`: grafo pequeño hecho a mano con resultado conocido; UCS y A* deben dar el mismo costo; validar en el grafo real contra `nx.shortest_path_length` **solo en las pruebas** para confirmar optimalidad (no en el planeador).

## 3. Selección de parejas de nodos

- [x] Definir la métrica de distancia para clasificar parejas: distancia geodésica en línea recta entre nodos (como el ejemplo con `geopy` del profesor). Anotarlo en [decisiones_tecnicas.md](decisiones_tecnicas.md).
- [x] Script que seleccione (con semilla aleatoria fija para que sea reproducible) y verifique que exista ruta entre los nodos:
  - [x] 5 parejas a **≤ 1000 m**.
  - [x] 5 parejas entre **1000 y 5000 m**.
  - [x] 5 parejas a **> 5000 m**.
- [x] Guardar las parejas en `data/parejas_componente2.csv` (origen, destino, distancia, categoría).

## 4. Benchmark

- [x] Script `experiments/componente2_benchmark.py` que corra los 7 algoritmos sobre las 15 parejas (105 corridas) y registre por corrida:
  - Tiempo de ejecución (`time.perf_counter()`).
  - Costo de la ruta en metros.
  - Número de nodos en la ruta.
  - Nodos expandidos.
  - Si terminó o excedió el tiempo límite.
- [x] Guardar en `results/componente2/resultados.csv`.
- [x] Gráficas en `results/componente2/`:
  - Tiempo promedio por algoritmo y categoría (barras, escala logarítmica si hace falta).
  - Costo de la ruta vs. la óptima (para mostrar que BFS, DFS y greedy no son óptimos).
  - Mapa de una pareja larga con las rutas de varios algoritmos superpuestas.

## 5. Elección del algoritmo por defecto

- [x] Analizar tiempo vs. calidad de ruta. Lo esperado es que **A\*** gane (óptimo y expande menos nodos que UCS), pero la decisión debe salir de los datos.
- [x] Documentar la decisión y su justificación en [decisiones_tecnicas.md](decisiones_tecnicas.md) y en el reporte.

## 6. Clase `RoutePlanner` (entregable para Max)

- [x] En `src/planner.py`:
  - `RoutePlanner(G, finder=None, algorithm="astar", weight="length")` (firma final en [arquitectura.md](arquitectura.md)).
  - `route(origin, destination)`: acepta IDs de nodo o tuplas `(lat, lon)`; si son coordenadas, usa el `NearestNodeFinder` de Daniel.
  - Devuelve `SearchResult` más la lista de coordenadas `(lat, lon)` de la ruta, para que Max la dibuje.
  - Permite cambiar el algoritmo (la interfaz tendrá un selector).
- [x] (Opcional) Guardar el orden de nodos expandidos para que la interfaz pueda **animar la exploración**; esto impresiona mucho en la demo.

## 7. Reporte

- [x] Sección del Componente 2: descripción breve de cada algoritmo, tabla de tiempos de las 105 corridas (o promedios por categoría), gráficas, análisis y justificación del algoritmo por defecto.

---

## Checklist de entrega a Max

Ver la sección "Carlos → Max" en [division_de_tareas.md](division_de_tareas.md).

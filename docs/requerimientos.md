# Requerimientos del proyecto

Este documento resume **todo lo que pide el profesor**. Úsenlo como checklist antes de entregar.

## Contexto general

- Los datos se obtienen de OpenStreetMap con la librería **OSMnx**.
- El grafo es **dirigido**: las aristas indican el sentido de circulación (`G.successors(n)`, `G.out_edges(n, data='length')`).
- Cada nodo tiene coordenadas `x` (longitud) e `y` (latitud) y un ID único de OSM.
- Las aristas pueden enriquecerse con velocidad (`speed_kph`) y tiempo de traslado (`travel_time`).
- Se debe elegir **una ciudad o zona urbana** y usarla durante todo el proyecto. El área debe ser lo bastante grande como para tener parejas de nodos a más de 5000 m (ver [decisiones_tecnicas.md](decisiones_tecnicas.md)).

## Restricciones importantes

- Lenguaje: **Python**.
- Para los algoritmos de búsqueda del Componente 2 **solo** se permite usar **SimpleAI** o una **implementación propia**. No se puede usar `networkx.shortest_path`, `ox.shortest_path` ni similares para resolver las rutas.
- Los tiempos se deben **medir y reportar** (construcción del árbol KD, búsquedas, algoritmos).

---

## Componente 1 — Búsqueda optimizada de vértices (árbol KD)

- [ ] Investigar y documentar cómo transformar latitud/longitud a las coordenadas planas del grafo (proyección, por ejemplo UTM con `ox.projection.project_graph` y `pyproj`).
- [ ] Construir un **árbol KD** con los vértices del grafo (en coordenadas proyectadas).
- [ ] **Reportar el tiempo de construcción** del árbol.
- [ ] Seleccionar **20 coordenadas (lat, lon)** de lugares reales dentro del mapa.
- [ ] Para cada coordenada, encontrar el vértice más cercano con el árbol KD y **reportar el tiempo** de cada búsqueda.
- [ ] Repetir con las mismas 20 coordenadas usando **búsqueda exhaustiva** (fuerza bruta) y reportar tiempos.
- [ ] Comparar ambos métodos y responder: **¿hay una diferencia importante en los tiempos?** Verificar que ambos métodos devuelvan el mismo nodo.

## Componente 2 — Planeador de rutas

- [x] Implementar (o usar con SimpleAI) los 7 algoritmos:
  - [x] BFS
  - [x] DFS
  - [x] UCS
  - [x] IDDFS
  - [x] Búsqueda bidireccional
  - [x] Búsqueda primero el mejor (greedy best-first)
  - [x] A*
- [x] Seleccionar **5 parejas** de vértices a **≤ 1000 m** y correr los 7 algoritmos en cada una.
- [x] Seleccionar **5 parejas** de vértices **entre 1000 y 5000 m** y correr los 7 algoritmos.
- [x] Seleccionar **5 parejas** de vértices a **> 5000 m** y correr los 7 algoritmos.
- [x] **Reportar los tiempos** de cada algoritmo en cada pareja (3 categorías × 5 parejas × 7 algoritmos = 105 corridas).
- [x] Con base en los resultados, **elegir el algoritmo por defecto** del planeador y justificarlo (A\*).

## Componente 3 — Servicio de emergencias

- [ ] Localizar en el mapa distintos **hospitales y centros de salud**.
- [ ] Determinar un **vértice del grafo cercano a cada hospital** (usando el árbol KD del Componente 1).
- [ ] Generar una **partición de Voronoi** del mapa que muestre las áreas de influencia de cada hospital.
- [ ] Implementar una aplicación que reciba una **localización** y, usando la partición de Voronoi, determine el **hospital correspondiente** y la **ruta** hacia él (usando el planeador del Componente 2).

## Video

- [ ] Video corto que muestre **cómo se usa la aplicación** y cómo se ven los resultados.
- [ ] No es necesario explicar algoritmos ni código; es una demostración de uso.

## Puntos extra para el examen (hasta 5)

- [ ] Interfaz de usuario que permita **seleccionar orígenes y destinos**.
- [ ] Para los 5 puntos: mostrar las **particiones de Voronoi** del servicio de emergencias y que la interfaz **realmente impresione** (mapa interactivo, animaciones, comparación de algoritmos, etc.).

---

## Entregables finales (resumen)

1. Código fuente en este repositorio.
2. Resultados de los experimentos (tablas CSV y gráficas) de los componentes 1 y 2.
3. Reporte/análisis con: método de proyección, tiempos del árbol KD vs. fuerza bruta, tabla comparativa de algoritmos, justificación del algoritmo por defecto, lista de hospitales y mapa de Voronoi.
4. Aplicación funcional del servicio de emergencias.
5. Video de demostración.
6. (Extra) Interfaz gráfica.

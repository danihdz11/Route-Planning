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
| 5 | Métrica para clasificar parejas por distancia | Carlos | Propuesto |
| 6 | SimpleAI o implementación propia | Carlos | Pendiente |
| 7 | Peso de las aristas | Carlos | Propuesto |
| 8 | Límite de tiempo para algoritmos lentos | Carlos | Propuesto |
| 9 | Algoritmo por defecto del planeador | Carlos | Pendiente (se decide con datos) |
| 10 | Qué cuenta como "hospital" | Max | Pendiente |
| 11 | Librería de la interfaz | Max | Propuesto |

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

- **Propuesta:** distancia geodésica en línea recta entre los nodos (`geopy.distance.distance` o haversine), igual que en el ejemplo del profesor. Se reporta también la longitud real de la ruta encontrada.

## 6. SimpleAI o implementación propia

- **Propuesta:** implementación propia, por el control sobre métricas (nodos expandidos, límites de tiempo) y la búsqueda bidireccional en grafo dirigido.
- **Decisión:** _pendiente_

## 7. Peso de las aristas

- **Propuesta:** `length` (metros) para el benchmark. Opcionalmente `travel_time` en la interfaz para dar tiempo estimado de llegada.

## 8. Límite de tiempo

- **Propuesta:** 60 s por corrida (sobre todo para IDDFS y DFS en distancias largas). Si se excede, se reporta como "no terminó" con el tiempo límite.

## 9. Algoritmo por defecto

- **Hipótesis:** A* con heurística de distancia en línea recta.
- **Decisión:** _pendiente, se decide con los resultados del benchmark_
- **Justificación:** _pendiente_

## 10. Qué cuenta como "hospital"

- **Opciones:** solo `amenity=hospital`, o incluir también `amenity=clinic` y `healthcare=centre`. Más puntos hacen un Voronoi más fino, pero pueden incluir consultorios pequeños que no atienden emergencias.
- **Decisión:** _pendiente_

## 11. Librería de la interfaz

- **Propuesta:** Streamlit + Folium (`streamlit-folium`), por rapidez de desarrollo y mapas interactivos en el navegador.

## 12. Conectividad del grafo

- **Decisión:** se conserva solo la **componente fuertemente conexa más grande** (`ox.truncate.largest_component(G, strongly=True)`).
- **Justificación:** el grafo es dirigido, y el recorte del área deja calles por las que se entra pero no se sale (o al revés). Así, **cualquier par de nodos tiene ruta**: Carlos no necesita descartar parejas y el servicio de emergencias de Max siempre encuentra ruta. Se quitaron 507 de 18,509 nodos (2.7%).

## 13. Ubicación del entorno virtual

- **Decisión:** el entorno virtual va **fuera del repo**, en `%USERPROFILE%\.venvs\route-planning`.
- **Justificación:** la ruta del repo dentro de OneDrive es tan larga que `pip` falla por el límite de 260 caracteres de Windows (`WinError 206`). Además, OneDrive intentaría sincronizar miles de archivos del entorno.

## Nota: servidores de Overpass

El servidor público `overpass-api.de` a veces está saturado (error 502). `src/graph_loader.py` prueba automáticamente servidores espejo (`maps.mail.ru`, `overpass.kumi.systems`). El grafo ya está guardado en `data/`, así que normalmente no hace falta volver a descargarlo. Max probablemente use la misma función (`with_overpass_fallback`) para descargar los hospitales.

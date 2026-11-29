# Registro de decisiones técnicas

Aquí se anotan las decisiones que afectan a todo el equipo. Cuando una decisión se tome, cambiar su estado a **Decidido** y llenar el campo de justificación.

| # | Decisión | Responsable | Estado |
|---|----------|-------------|--------|
| 1 | Ciudad / zona y radio del grafo | Daniel | Pendiente |
| 2 | Tipo de red | Daniel | Propuesto |
| 3 | Sistema de coordenadas proyectado | Daniel | Propuesto |
| 4 | Árbol KD propio o de librería | Daniel | Propuesto |
| 5 | Métrica para clasificar parejas por distancia | Carlos | Propuesto |
| 6 | SimpleAI o implementación propia | Carlos | Pendiente |
| 7 | Peso de las aristas | Carlos | Propuesto |
| 8 | Límite de tiempo para algoritmos lentos | Carlos | Propuesto |
| 9 | Algoritmo por defecto del planeador | Carlos | Pendiente (se decide con datos) |
| 10 | Qué cuenta como "hospital" | Max | Pendiente |
| 11 | Librería de la interfaz | Max | Propuesto |

---

## 1. Ciudad / zona y radio del grafo

- **Propuesta:** zona metropolitana de Guadalajara centrada en el Tec de Monterrey campus Guadalajara (como el ejemplo del profesor) con `dist` entre 8000 y 10000 m.
- **Requisitos:** que haya parejas de nodos a más de 5000 m, suficientes hospitales (al menos 8–10) para un Voronoi interesante, y que el grafo no sea tan grande que los benchmarks tarden horas.
- **Decisión:** _pendiente_
- **Justificación:** _pendiente_

## 2. Tipo de red

- **Propuesta:** `network_type='drive'` (el servicio de emergencias es en vehículo).

## 3. Sistema de coordenadas proyectado

- **Propuesta:** UTM obtenida automáticamente con `ox.projection.project_graph(G)`. Para Guadalajara corresponde a UTM zona 13N (EPSG:32613). Las conversiones se hacen con `pyproj.Transformer.from_crs("EPSG:4326", crs, always_xy=True)`.

## 4. Árbol KD

- **Propuesta:** implementación propia (más valor académico), validada contra `scipy.spatial.KDTree`.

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

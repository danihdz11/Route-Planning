# División de tareas

El proyecto se divide en **3 fases secuenciales**. Cada integrante se encarga de una fase completa, y cada fase deja listo lo que la siguiente necesita.

```mermaid
flowchart LR
    F1["Fase 1 - Daniel<br/>Setup + grafo<br/>Proyección lat/lon<br/>Árbol KD + benchmark"]
    F2["Fase 2 - Carlos<br/>7 algoritmos de búsqueda<br/>Benchmark de 105 corridas<br/>Planeador por defecto"]
    F3["Fase 3 - Max<br/>Hospitales + Voronoi<br/>Servicio de emergencias<br/>Interfaz gráfica + video"]
    F1 -->|NearestNodeFinder| F2
    F2 -->|RoutePlanner| F3
```

## Resumen por integrante

### 1. Daniel — Fase 1: base del proyecto y Componente 1

- Crear la estructura del repositorio, el entorno y las dependencias.
- Elegir la ciudad/zona y descargar el grafo; guardarlo en disco para que todos usen **el mismo grafo**.
- Implementar la conversión lat/lon ↔ coordenadas proyectadas.
- Implementar el árbol KD y la búsqueda exhaustiva.
- Benchmark con 20 coordenadas y reporte de tiempos.
- Entregar el módulo `NearestNodeFinder` que usan Carlos y Max.

Detalle: [fase1_daniel.md](fase1_daniel.md)

### 2. Carlos — Fase 2: Componente 2 (planeador de rutas)

- Implementar BFS, DFS, UCS, IDDFS, bidireccional, primero el mejor y A* con una interfaz común.
- Seleccionar las 15 parejas de nodos (5 por categoría de distancia).
- Benchmark de las 105 corridas y reporte de tiempos.
- Elegir el algoritmo por defecto y entregar la clase `RoutePlanner` que usa Max.

Detalle: [fase2_carlos.md](fase2_carlos.md)

### 3. Max — Fase 3: Componente 3, interfaz y video

- Obtener hospitales y centros de salud y asociarlos a su nodo más cercano.
- Generar la partición de Voronoi recortada al área del mapa.
- Implementar el servicio de emergencias: localización → celda de Voronoi → hospital → ruta.
- Construir la interfaz gráfica (puntos extra) con mapa interactivo y Voronoi.
- Coordinar y grabar el video de demostración.

Detalle: [fase3_max.md](fase3_max.md)

## Criterios de entrega entre fases ("handoff")

Una fase se considera terminada y lista para la siguiente cuando cumple lo siguiente.

### Daniel → Carlos

- [x] `python -m src.graph_loader` (o equivalente) carga el grafo desde `data/` sin volver a descargarlo.
- [x] `NearestNodeFinder.find(lat, lon)` devuelve el ID del nodo más cercano y está probado.
- [x] Funciones de distancia (`haversine` / euclidiana proyectada) disponibles en `src/utils/` para que Carlos las use como heurísticas.
- [x] Resultados del Componente 1 guardados en `results/componente1/`.
- [x] La ciudad y los parámetros del grafo están anotados en [decisiones_tecnicas.md](decisiones_tecnicas.md).

### Carlos → Max

- [x] Los 7 algoritmos regresan un `SearchResult` con la misma estructura (ver [arquitectura.md](arquitectura.md)).
- [x] `RoutePlanner(G, finder).route(origen, destino)` funciona tanto con IDs de nodo como con coordenadas (lat, lon). Sin `finder` solo acepta IDs de nodo.
- [x] El algoritmo por defecto está definido y justificado en [decisiones_tecnicas.md](decisiones_tecnicas.md) (A\*).
- [x] Resultados del Componente 2 guardados en `results/componente2/`.

### Max → Entrega final

- [ ] El servicio de emergencias funciona de punta a punta.
- [ ] La interfaz corre con un solo comando documentado en el `README.md` raíz.
- [ ] Video grabado.
- [ ] Checklist de [requerimientos.md](requerimientos.md) completo.

## Tareas compartidas (todos)

- Cada quien escribe la sección del reporte correspondiente a su fase (método, tablas, gráficas y conclusiones).
- Cada quien revisa el Pull Request de quien le entrega: Carlos revisa el de Daniel, Max revisa el de Carlos y Daniel revisa el de Max.
- Mientras no les toca su fase, conviene adelantar la investigación: Carlos puede estudiar SimpleAI y los algoritmos; Max puede investigar Voronoi con `scipy`/`shapely` y opciones de interfaz (Streamlit + Folium).
- Todos aparecen en el video explicando la parte que desarrollaron.

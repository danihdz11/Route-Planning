# Route-Planning — Planeación de rutas con algoritmos de búsqueda

Plataforma en **Python** que, a partir de datos reales de OpenStreetMap (vía OSMnx), permite:

1. Encontrar de forma eficiente el vértice del grafo más cercano a una coordenada GPS (árbol KD).
2. Planear rutas entre dos puntos comparando 7 algoritmos de búsqueda.
3. Calcular la ruta al hospital más cercano usando una partición de Voronoi.
4. (Extra) Interfaz gráfica para seleccionar orígenes/destinos y visualizar Voronoi.

## Instalación

Se requiere **Python 3.11**. El entorno virtual se crea **fuera de la carpeta del repo**: dentro de OneDrive la ruta es tan larga que Windows no deja instalar paquetes (límite de 260 caracteres) y además OneDrive intentaría sincronizar miles de archivos.

```powershell
py -3.11 -m venv "$env:USERPROFILE\.venvs\route-planning"
& "$env:USERPROFILE\.venvs\route-planning\Scripts\Activate.ps1"
pip install -r requirements.txt
```

En macOS / Linux:

```bash
python3.11 -m venv ~/.venvs/route-planning
source ~/.venvs/route-planning/bin/activate
pip install -r requirements.txt
```

## Uso

Todos los comandos se ejecutan desde la raíz del repo con el entorno activado.

```powershell
# Cargar el grafo de data/ y mostrar sus estadísticas (lo descarga solo si no existe; --forzar para volver a descargarlo)
python -m src.graph_loader

# Componente 1: árbol KD vs. búsqueda exhaustiva (resultados en results/componente1/)
python -m experiments.componente1_benchmark

# Componente 2: 7 algoritmos × 15 parejas = 105 corridas (resultados en results/componente2/)
python -m experiments.componente2_benchmark            # --nuevas para volver a sortear las parejas

# Pruebas
python -m pytest
```

Uso desde código:

```python
from src.graph_loader import load_graph
from src.nearest import NearestNodeFinder

G = load_graph()                      # grafo en lat/lon
G_proj = load_graph(projected=True)   # grafo en metros (UTM 13N)
finder = NearestNodeFinder(G_proj)    # construye el árbol KD
node_id, dist_m = finder.find(20.6769, -103.4320)

from src.planner import RoutePlanner
planner = RoutePlanner(G, finder)     # A* por defecto
r = planner.route((20.6769, -103.4320), (20.7213, -103.3923))   # (lat, lon) o IDs de nodo
print(r.cost, r.nodes_expanded, r.elapsed)                      # metros, nodos, segundos
coords = planner.path_coords(r.path)                            # [(lat, lon), ...] para dibujar
planner.route(r.path[0], r.path[-1], algorithm="bidirectional") # cualquiera de los 7 algoritmos
```

## Equipo y orden de trabajo

| Orden | Integrante | Fase | Documento |
|-------|-----------|------|-----------|
| 1 | Daniel | Fase 1: base del proyecto + Componente 1 (árbol KD) | [docs/fase1_daniel.md](docs/fase1_daniel.md) |
| 2 | Carlos | Fase 2: Componente 2 (planeador de rutas) | [docs/fase2_carlos.md](docs/fase2_carlos.md) |
| 3 | Max | Fase 3: Componente 3 (emergencias + Voronoi) + interfaz + video | [docs/fase3_max.md](docs/fase3_max.md) |

## Documentación

- [requerimientos.md](docs/requerimientos.md): todo lo que el proyecto **debe** tener según las instrucciones (checklist de entrega).
- [division_de_tareas.md](docs/division_de_tareas.md): resumen de la división, dependencias entre fases y criterios de entrega entre integrantes.
- [fase1_daniel.md](docs/fase1_daniel.md): tareas detalladas de Daniel.
- [fase2_carlos.md](docs/fase2_carlos.md): tareas detalladas de Carlos.
- [fase3_max.md](docs/fase3_max.md): tareas detalladas de Max.
- [arquitectura.md](docs/arquitectura.md): estructura de carpetas, módulos y las interfaces (funciones/clases) que cada fase le entrega a la siguiente.
- [entorno_y_convenciones.md](docs/entorno_y_convenciones.md): instalación, dependencias, flujo de Git y estilo de código.
- [decisiones_tecnicas.md](docs/decisiones_tecnicas.md): registro de decisiones (ciudad elegida, métrica de distancia, algoritmo por defecto, etc.).
- [reporte/](docs/reporte/): notas técnicas por componente ([Componente 1](docs/reporte/componente1.md), [Componente 2](docs/reporte/componente2.md)).

## Reporte de entrega

[reporte_final/reporte.md](reporte_final/reporte.md): el reporte que se entrega (sin código). Cada integrante llena su sección.

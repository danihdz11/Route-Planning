# Entorno y convenciones

## Entorno de Python

- **Python 3.11** (recomendado; OSMnx 2.x requiere Python 3.9 o superior). Todos deben usar la misma versión.
- Entorno virtual **fuera del repo**. Dentro de OneDrive la ruta excede el límite de 260 caracteres de Windows y `pip` falla con `WinError 206`; ver [decisiones_tecnicas.md](decisiones_tecnicas.md):

```powershell
py -3.11 -m venv "$env:USERPROFILE\.venvs\route-planning"
& "$env:USERPROFILE\.venvs\route-planning\Scripts\Activate.ps1"
pip install -r requirements.txt
```

- En macOS/Linux: `python3.11 -m venv ~/.venvs/route-planning && source ~/.venvs/route-planning/bin/activate && pip install -r requirements.txt` (con Homebrew: `brew install python@3.11`).
- En Cursor/VS Code, seleccionar ese intérprete con *Python: Select Interpreter*.

> En Windows, `geopandas`/`shapely`/`pyproj` ya se instalan con *wheels* desde pip. Si hay problemas, usar conda: `conda create -n rutas -c conda-forge python=3.11 osmnx`.

## Dependencias previstas

| Paquete | Uso |
|---------|-----|
| `osmnx` | Descargar grafo y hospitales de OpenStreetMap |
| `networkx` | Estructura del grafo (no usar sus algoritmos de rutas en el planeador) |
| `geopandas`, `shapely` | Geometrías, Voronoi recortado, point-in-polygon |
| `pyproj` | Conversión lat/lon ↔ UTM |
| `geopy` | Distancia geodésica entre coordenadas |
| `numpy`, `pandas` | Cálculos y tablas de resultados |
| `scipy` | Voronoi (`scipy.spatial.Voronoi`) y KDTree de referencia |
| `matplotlib` | Gráficas de benchmarks y mapas estáticos |
| `simpleai` | Opcional, si se decide usarla para los algoritmos |
| `folium`, `streamlit`, `streamlit-folium` | Interfaz gráfica (extra) |
| `pytest` | Pruebas |

Las versiones exactas están fijadas en `requirements.txt`.

## Flujo de Git

- Rama principal: `main` (siempre debe funcionar).
- Una rama por fase/tarea:
  - `fase1/setup`, `fase1/kdtree`, ...
  - `fase2/algoritmos`, `fase2/benchmark`, ...
  - `fase3/voronoi`, `fase3/ui`, ...
- Integración por **Pull Request**; lo revisa el integrante que recibe la fase (ver [division_de_tareas.md](division_de_tareas.md)).
- Mensajes de commit cortos en español y en imperativo: `Agrega árbol KD`, `Corrige heurística de A*`.
- **No subir** archivos pesados ni generados: `.venv/`, `cache/` (OSMnx), `__pycache__/`. Los grafos de `data/` (≈ 20 MB cada uno) sí se suben, para que todos trabajen exactamente con el mismo grafo.

## Estilo de código

- PEP 8, nombres en inglés para el código (funciones, variables y clases) y documentación y reporte en español. Lo importante es mantener la consistencia.
- Type hints en las funciones públicas (las de [arquitectura.md](arquitectura.md)).
- Docstrings cortos en las funciones públicas.
- Nada de rutas absolutas: usar `src/config.py` y `pathlib`.
- Los scripts de `experiments/` deben ser reproducibles: semilla fija (`random.seed(42)`) y resultados guardados en `results/`.

## Medición de tiempos

- Usar `time.perf_counter()`, no `time.time()`.
- No medir la carga del grafo dentro del tiempo de un algoritmo.
- Para operaciones muy rápidas (búsquedas en el árbol KD), repetir N veces y reportar el promedio (o usar `timeit`).
- Reportar en una unidad legible (ms o µs) y siempre indicar la unidad en tablas y gráficas.
- Correr los benchmarks en la misma computadora y anotar sus especificaciones en el reporte.

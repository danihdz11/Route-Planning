# Componente 3 — Servicio de emergencias

**Responsable:** Max

Tablas generadas automáticamente en [`results/componente3/resumen.md`](../../results/componente3/resumen.md). Para reproducir: `python -m experiments.componente3_demo` (`--descargar` vuelve a bajar los hospitales de OSM). La versión para entregar (sin código) es la sección 4 de [`reporte_final/reporte.md`](../../reporte_final/reporte.md).

## 1. Implementación (`src/emergency/`)

| Módulo | Qué hace |
|---|---|
| `hospitals.py` | `ox.features_from_point` con `amenity`/`healthcare` = hospital, clinic, centre → filtro (decisión #10) → centroide en UTM → nodo más cercano con `NearestNodeFinder.find_xy` (árbol KD) → `data/hospitales.geojson`. |
| `voronoi.py` | `shapely.voronoi_polygons(ordered=True)` en UTM, recortado al casco convexo de los nodos → `data/voronoi.geojson` (decisión #15). |
| `service.py` | `EmergencyService`: lat/lon → UTM → celda (`sindex`, árbol R) → hospital → A* con `RoutePlanner` → coords, distancia, ETA. `nearest_by_network`: UCS propia que se detiene en el primer nodo-hospital (para evaluar el Voronoi). |
| `src/ui/app.py` | Interfaz Streamlit + Folium (planeador, emergencias, resultados). |

Casos borde: punto a ≤500 m fuera del mapa → hospital más cercano en línea recta; más lejos → `OutsideMapError`. Sin ruta al hospital de la celda → siguiente hospital más cercano.

## 2. Validación (`tests/test_emergency.py`, 7 pruebas)

- Todos los hospitales tienen nodo en el grafo, a menos de 500 m, y nombres únicos.
- Las celdas cubren exactamente el contorno del mapa, sin traslaparse, y cada hospital está dentro de su celda.
- En 200 puntos al azar, la celda que regresa `locate` es la del hospital más cercano en línea recta.
- La ruta termina en el nodo del hospital asignado; distancia y ETA positivas.
- `nearest_by_network` nunca da un costo mayor que la ruta al hospital de la celda.
- Una ubicación en la Ciudad de México lanza `OutsideMapError`.
- Ejemplo de 2 semillas: la frontera es la mediatriz.

## 3. Resultados

Equipo: Intel Core Ultra 7 155H, 16 GB, Windows 11, Python 3.13.

- 40 registros de OSM → 20 hospitales/centros de salud. Distancia a su nodo: mediana ~55 m; máximo 226 m (Hospital Dr. Ángel Leaño, dentro del campus UAG).
- Construcción del Voronoi: ~0.1 s. Búsqueda de la celda: 0.26 ms en promedio. A* al hospital: 1.7 ms en promedio (máx. ~6 ms).
- Celdas de 0.72 km² (IMSS 53, zona centro) a 51 km² (Hospital Real de San José, poniente).
- **Voronoi vs. hospital más cercano por calle (500 nodos al azar): coincide en el 69%.** Cuando no coincide, la ruta es 816 m (24%) más larga en promedio. 113 de los 155 desacuerdos están en tres celdas grandes de la periferia (Real de San José, Ángel Leaño, Jardines de Guadalupe), donde acierta solo el 43%; en el resto, el 86%.

Archivos: [`voronoi.png`](../../results/componente3/voronoi.png), [`voronoi.html`](../../results/componente3/voronoi.html), [`rutas_ejemplo.png`](../../results/componente3/rutas_ejemplo.png), [`rutas_ejemplo.html`](../../results/componente3/rutas_ejemplo.html), [`ejemplos.csv`](../../results/componente3/ejemplos.csv), [`voronoi_vs_calle.csv`](../../results/componente3/voronoi_vs_calle.csv), [`hospitales.csv`](../../results/componente3/hospitales.csv).

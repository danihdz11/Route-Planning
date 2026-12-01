# Fase 3 — Max: Componente 3 (servicio de emergencias), interfaz y video

**Objetivo:** dada una ubicación, encontrar el hospital correspondiente mediante una partición de Voronoi y trazar la ruta; además, construir la interfaz gráfica (puntos extra) y coordinar el video.

**Depende de:** Daniel (`NearestNodeFinder`, conversión de coordenadas) y Carlos (`RoutePlanner`).
**Entrega:** proyecto final.

---

## 1. Hospitales y centros de salud

- [x] Descargar hospitales con OSMnx dentro de la misma zona del grafo:
  ```python
  tags = {"amenity": ["hospital", "clinic"], "healthcare": ["hospital", "clinic", "centre"]}
  hospitals = ox.features_from_point(centro, tags=tags, dist=DIST)
  ```
  (o `features_from_address` / `features_from_polygon` con el contorno del grafo).
- [x] Limpiar los datos: muchos vienen como polígonos, así que hay que usar su centroide (calculado en coordenadas proyectadas). Quitar duplicados y los que no tengan nombre o estén fuera del área del grafo.
- [x] Decidir si se incluyen clínicas/centros de salud o solo hospitales y anotarlo en [decisiones_tecnicas.md](decisiones_tecnicas.md).
- [x] Para cada hospital, encontrar su **nodo más cercano** con `NearestNodeFinder` (Componente 1).
- [x] Guardar en `data/hospitales.csv` o `.geojson` (nombre, lat, lon, x, y, node_id).
- [x] Verificar que desde la mayoría del grafo haya ruta hacia el nodo de cada hospital (grafo dirigido: algunos nodos pueden quedar en componentes aislados).

## 2. Partición de Voronoi

- [x] Calcular el diagrama de Voronoi con los hospitales como semillas, **en coordenadas proyectadas**:
  - Opción A: `scipy.spatial.Voronoi` y luego reconstruir las regiones infinitas.
  - Opción B (más sencilla): `shapely.ops.voronoi_diagram` con un `envelope`.
- [x] **Recortar** las celdas al contorno del área del mapa (casco convexo de los nodos o polígono de la zona) con `shapely`.
- [x] Guardar las celdas como `GeoDataFrame` (`hospital_id`, `geometry`) en `data/voronoi.geojson`.
- [x] Generar una imagen estática: grafo de fondo + celdas coloreadas + hospitales. Guardar en `results/componente3/voronoi.png`.

## 3. Servicio de emergencias

- [x] En `src/emergency/service.py`, la clase `EmergencyService` con `nearest_hospital_route(lat, lon)`:
  1. Convertir (lat, lon) a coordenadas proyectadas (`coordinates.latlon_to_xy`).
  2. Encontrar la **celda de Voronoi que contiene el punto** (point-in-polygon; para hacerlo eficiente se puede usar el índice espacial `sindex` de geopandas).
  3. Obtener el hospital de esa celda.
  4. Usar `RoutePlanner` para calcular la ruta del nodo más cercano al usuario hasta el nodo del hospital.
  5. Devolver hospital, ruta, distancia y tiempo estimado (`travel_time`).
- [x] Manejar casos borde: punto fuera del mapa o sin ruta disponible (en ese caso, probar con el siguiente hospital más cercano).
- [x] Script de demostración `experiments/componente3_demo.py` con varias ubicaciones de ejemplo y mapas de las rutas resultantes.
- [x] (Recomendado para el reporte) Discutir la limitación: Voronoi usa distancia euclidiana, mientras que la ruta real va por calles, así que el hospital "de la celda" no siempre es el más cercano por calle. Se puede comparar en algunos puntos contra el hospital más cercano por distancia de ruta.

## 4. Interfaz gráfica (puntos extra, hasta 5)

Propuesta: **Streamlit + Folium** (`streamlit-folium`), que permite un mapa interactivo en el navegador con poco código. Alternativas: Dash, o Flask + Leaflet.

Mínimo para los puntos:
- [x] Mapa interactivo de la zona.
- [x] Selección de **origen y destino** haciendo clic en el mapa o buscando por dirección.
- [x] Trazado de la ruta calculada.
- [x] Modo **emergencia**: clic en un punto → muestra el hospital asignado y la ruta.
- [x] Mostrar las **particiones de Voronoi** coloreadas, con marcadores de hospitales.

Ideas para "impresionar al profesor":
- [x] Selector de algoritmo y modo comparación: varias rutas superpuestas con su tiempo, distancia y nodos expandidos.
- [x] Animación de los nodos explorados por el algoritmo (usando lo que guarde el `RoutePlanner`).
- [x] Panel con métricas: distancia, tiempo estimado de llegada y tiempo de cómputo.
- [x] Resaltar la celda de Voronoi en la que cae el usuario.
- [x] Botón "usar mi ubicación" o búsqueda por dirección (geocodificación con `ox.geocode`).
- [x] Tema visual cuidado (mapa oscuro, colores consistentes, iconos de hospital).
- [x] Pestaña con los resultados de los benchmarks de los componentes 1 y 2 (gráficas).

Notas técnicas:
- [x] Cargar el grafo, el árbol KD y el Voronoi **una sola vez** (`@st.cache_resource`), porque si no, la app se vuelve lenta.
- [x] La app se ejecuta con un solo comando: `streamlit run src/ui/app.py`. Documentarlo en el `README.md` raíz.

## 5. Video

- [x] Escribir un guion corto (ver [guion_video.md](guion_video.md)) (2–5 min) de demostración de uso:
  1. Presentación del proyecto y la ciudad elegida.
  2. Planeador de rutas: elegir origen y destino y mostrar la ruta (y la comparación de algoritmos si existe).
  3. Servicio de emergencias: mostrar el Voronoi y hacer clic en varios puntos para ver la ruta al hospital.
  4. Cierre.
- [ ] Coordinar con Daniel y Carlos para que cada uno presente su parte.
- [ ] Grabar (OBS o similar), editar y subir; poner la liga en el `README.md`.

## 6. Reporte

- [x] Sección del Componente 3: fuentes de datos de hospitales, lista de hospitales, mapa de Voronoi, explicación del flujo del servicio y ejemplos.
- [ ] Revisar el checklist completo de [requerimientos.md](requerimientos.md) antes de entregar.

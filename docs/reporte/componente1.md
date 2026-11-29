# Componente 1 — Búsqueda optimizada de vértices en el mapa

**Responsable:** Daniel

Las tablas completas, generadas automáticamente, están en [`results/componente1/resumen.md`](../../results/componente1/resumen.md) y los datos crudos en [`results/componente1/tiempos.csv`](../../results/componente1/tiempos.csv). Para reproducir: `python -m experiments.componente1_benchmark`.

## 1. Zona de estudio y grafo

- **Zona:** área de 16 × 16 km centrada en el Tec de Monterrey campus Guadalajara (Zapopan, Jalisco), es decir, `dist=8000` m hacia cada lado.
- **Red:** `network_type="drive"` (calles transitables en automóvil).
- **Preparación:** se conservó solo la **componente fuertemente conexa más grande** del grafo dirigido. Con esto, desde cualquier nodo se puede llegar a cualquier otro, algo necesario para los componentes 2 y 3. El grafo original tenía 18,509 nodos; se quitaron 507 (2.7%), casi todos calles sin salida cortadas por el borde del área.
- **Tamaño final:** 18,002 nodos y 39,133 aristas.
- A las aristas se les agregó `speed_kph` y `travel_time` con `ox.routing.add_edge_speeds` y `ox.routing.add_edge_travel_times`.

## 2. De latitud/longitud a coordenadas del grafo

Un GPS entrega posiciones en el sistema **WGS84 (EPSG:4326)**: latitud y longitud en grados sobre un elipsoide. En ese sistema la distancia euclidiana entre dos pares (lat, lon) **no** es una distancia real. Un grado de longitud mide unos 111 km en el ecuador, pero solo 104 km en Guadalajara (latitud 20.7°), porque se multiplica por cos(latitud). Para medir distancias habría que usar fórmulas sobre la esfera, como haversine.

Por eso el grafo se **proyecta** a un sistema plano en metros. `ox.projection.project_graph(G)` elige automáticamente la zona **UTM** (Universal Transversal de Mercator) que corresponde al centro del grafo. Para Guadalajara es la **zona 13 Norte (EPSG:32613)**. Dentro de una zona UTM la distorsión es menor a 0.1%, así que la distancia euclidiana entre dos puntos proyectados es prácticamente su distancia real en metros. Esa propiedad es la que necesita el árbol KD.

Para transformar una posición del usuario se usa `pyproj` (`src/coordinates.py`):

```python
transformer = Transformer.from_crs("EPSG:4326", "EPSG:32613", always_xy=True)
x, y = transformer.transform(lon, lat)   # ojo: con always_xy el orden es (lon, lat)
```

La transformación inversa (`xy_to_latlon`) se usa para dibujar en mapas web, que trabajan en lat/lon.

**Validación** (pruebas en `tests/test_nearest.py`):

- La conversión de ida y vuelta lat/lon → UTM → lat/lon recupera el punto original con error menor a 10⁻⁹ grados.
- La distancia euclidiana en UTM entre Plaza Galerías y la Basílica de Zapopan difiere menos de 0.5% de la distancia haversine.

## 3. Árbol KD

Implementación propia en `src/kdtree.py`:

- **Construcción:** recursiva. En cada nivel se alterna el eje de corte (x, luego y) y se usa como pivote el punto **mediano**, encontrado con `numpy.argpartition` en O(n). La complejidad total es O(n log n) y el árbol queda balanceado: su altura es 15, igual a la mínima teórica ⌈log₂(18,003)⌉.
- **Búsqueda del vecino más cercano:** baja primero por la rama del lado de la consulta. Al regresar, solo explora la otra rama si la distancia de la consulta al plano de corte es menor que la mejor distancia encontrada hasta ese momento (**poda**). Complejidad O(log n) en promedio.
- Cada nodo del árbol guarda el ID de OSM del vértice.

Como referencia también se midió `scipy.spatial.KDTree`, que está implementado en C.

## 4. Resultados

Equipo: Intel Core i5-1135G7 (2.4 GHz), 8 GB de RAM, Windows 11, Python 3.11. Para cada coordenada y método se hicieron 5 rondas de muchas repeticiones y se tomó la ronda más rápida, para quitar el ruido del sistema operativo.

### Tiempo de construcción del árbol

| Árbol | Tiempo |
|---|---|
| KD propio (promedio de 5 construcciones) | ≈ 110–155 ms |
| `scipy.spatial.KDTree` | ≈ 8–17 ms |

La construcción solo se hace **una vez**, al iniciar la aplicación, así que su costo se amortiza entre todas las búsquedas.

### Tiempo de búsqueda (promedio de las 20 coordenadas)

| Método | Tiempo por búsqueda | Complejidad |
|---|---|---|
| Árbol KD propio | ≈ 28–30 µs | O(log n) |
| Exhaustiva en Python puro | ≈ 6,800–7,600 µs (≈ 7 ms) | O(n) |
| Exhaustiva vectorizada con NumPy | ≈ 290–355 µs | O(n) |
| `scipy.spatial.KDTree` | ≈ 18–21 µs | O(log n) |

Los rangos corresponden a varias corridas completas del experimento; la última está en `resumen.md`.

- Los cuatro métodos, y también `ox.distance.nearest_nodes` de OSMnx, devolvieron **exactamente el mismo nodo en las 20 coordenadas**.
- En promedio, el árbol KD revisa solo **32 de 18,002 nodos** por búsqueda.

![Comparación de tiempos](../../results/componente1/comparacion.png)

![20 coordenadas y su nodo más cercano](../../results/componente1/mapa_coordenadas.png)

## 5. ¿Hay una diferencia importante en los tiempos?

**Sí.** Con las mismas 20 coordenadas, el árbol KD es en promedio **entre 230 y 260 veces más rápido** que la búsqueda exhaustiva escrita en Python, y entre 80 y 590 veces según la coordenada. La búsqueda exhaustiva tiene que calcular la distancia a los 18,002 nodos en cada consulta. El árbol, gracias a la poda, revisa unos 32.

La diferencia crece con el tamaño del mapa. La búsqueda exhaustiva escala linealmente: un grafo de un millón de nodos tardaría unos 0.4 s por consulta. El árbol KD solo necesitaría unos 6 niveles más de profundidad (log₂ 10⁶ ≈ 20), así que seguiría en decenas de microsegundos.

Incluso la versión vectorizada con NumPy, que aprovecha código en C, es unas 10 veces más lenta que el árbol KD escrito en Python puro. Mejorar la constante no compensa una complejidad peor.

**Costo de construcción.** Construir el árbol (≈ 0.13 s) equivale a unas 20 búsquedas exhaustivas, así que desde la consulta número 20 ya conviene. En la aplicación, que hará cientos de consultas (selección de origen y destino, hospitales, interfaz), conviene claramente.

### Observación: el caso del Estadio Akron

La búsqueda más lenta del árbol fue la del Estadio Akron (≈ 90 µs, 90 nodos revisados, contra unos 30 en promedio). Es también la coordenada más lejana a su nodo más cercano (708 m), porque el geocodificador devuelve el centro del estadio y alrededor solo hay estacionamientos y vialidades privadas, que no forman parte de la red `drive`. Si el vecino más cercano está lejos, el radio de búsqueda es grande, se cruzan más planos de corte y la poda descarta menos ramas. Aun así, fue 79 veces más rápido que la búsqueda exhaustiva.

## 6. Conclusión

El árbol KD sobre las coordenadas proyectadas (UTM) resuelve correctamente la búsqueda del vértice más cercano, y lo hace dos órdenes de magnitud más rápido que la búsqueda exhaustiva. Es el método que usa el resto del proyecto (`NearestNodeFinder`): el planeador de rutas lo usa para convertir lo que el usuario selecciona en el mapa a nodos del grafo, y el servicio de emergencias para asociar cada hospital a su vértice.

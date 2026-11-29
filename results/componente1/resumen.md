# Componente 1 — Resultados

- Zona: Tec de Monterrey campus Guadalajara, Zapopan, Jalisco, 45201, México, radio 8000 m, red `drive`
- Nodos: 18,002 | Aristas: 39,133 | CRS proyectado: `EPSG:32613`
- Altura del árbol KD: 15 (mínima teórica: 15)
- Equipo: Intel64 Family 6 Model 140 Stepping 1, GenuineIntel | Windows | Python 3.11.0

## Tiempo de construcción

| Árbol | Tiempo |
|---|---|
| KD propio (promedio de 5) | 202.1 ms |
| KD propio (mínimo) | 183.8 ms |
| `scipy.spatial.KDTree` (referencia) | 12.7 ms |

## Tiempo promedio de búsqueda (20 coordenadas, mejor de 5 rondas por coordenada)

| Método | Promedio por búsqueda | Complejidad |
|---|---|---|
| Árbol KD propio | 31.53 µs | O(log n) promedio |
| Exhaustiva (Python puro) | 7,227.09 µs | O(n) |
| Exhaustiva vectorizada (NumPy) | 325.32 µs | O(n) |
| `scipy.spatial.KDTree` (referencia) | 20.48 µs | O(log n) promedio |

- El árbol KD es **229x** más rápido que la búsqueda exhaustiva en Python puro.
- En promedio el árbol KD revisa **32** nodos de 18,002.
- Los 4 métodos y `ox.distance.nearest_nodes` coinciden en 20/20 coordenadas.

## Detalle por coordenada

| # | Lugar | Nodo | Dist. (m) | KD (µs) | Exhaustiva (µs) | NumPy (µs) | Speedup |
|---|---|---|---|---|---|---|---|
| 1 | Tec de Monterrey campus Guadalajara | 6132950754 | 251.6 | 40.05 | 8,227 | 361 | 205x |
| 2 | Plaza Galerías Guadalajara | 1479773749 | 158.1 | 18.84 | 8,627 | 328 | 458x |
| 3 | Andares | 7542085572 | 61.5 | 20.72 | 7,466 | 389 | 360x |
| 4 | Estadio Akron | 8253631989 | 707.9 | 88.32 | 7,629 | 321 | 86x |
| 5 | Universidad Panamericana | 7741544940 | 103.5 | 34.32 | 10,761 | 601 | 314x |
| 6 | Bosque Los Colomos | 8333012473 | 231.9 | 43.53 | 6,983 | 280 | 160x |
| 7 | Glorieta Minerva | 1453370879 | 47.6 | 22.66 | 8,419 | 433 | 372x |
| 8 | Basílica de Zapopan | 1769525351 | 58.7 | 58.29 | 7,151 | 290 | 123x |
| 9 | Universidad Autónoma de Guadalajara | 3860456116 | 272.1 | 23.15 | 7,302 | 288 | 315x |
| 10 | Auditorio Telmex | 7767887407 | 89.6 | 15.78 | 6,569 | 269 | 416x |
| 11 | Valle Real | 4610791436 | 360.4 | 45.34 | 6,682 | 283 | 147x |
| 12 | Plaza Pabellón | 1689479767 | 126.7 | 14.82 | 6,518 | 289 | 440x |
| 13 | Ciudad Granja | 1381333868 | 88.7 | 18.94 | 6,642 | 296 | 351x |
| 14 | Puerta de Hierro | 2963855241 | 426.6 | 36.74 | 6,551 | 369 | 178x |
| 15 | Real Center | 7695765271 | 180.9 | 49.18 | 6,498 | 285 | 132x |
| 16 | Rancho Contento | 4321082650 | 24.1 | 14.23 | 6,532 | 301 | 459x |
| 17 | Colinas de San Javier | 1376387375 | 91.2 | 25.38 | 6,422 | 285 | 253x |
| 18 | Plaza Bonita | 8343996705 | 68.1 | 21.32 | 6,471 | 282 | 303x |
| 19 | Parque Metropolitano de Guadalajara | 4729987270 | 287.8 | 26.39 | 6,499 | 274 | 246x |
| 20 | CUCBA (UdeG Las Agujas) | 1421357653 | 282.6 | 12.65 | 6,593 | 282 | 521x |

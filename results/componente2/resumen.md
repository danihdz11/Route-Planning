# Componente 2 — Resultados

- Grafo: Tec de Monterrey campus Guadalajara, Zapopan, Jalisco, 45201, México, radio 8000 m, red `drive`
- Peso de las aristas: `length` (metros). Distancia para clasificar parejas: línea recta (haversine).
- Corridas: 105 (15 parejas × 7 algoritmos). Límite de tiempo: 60 s; corridas que lo excedieron: 0.
- Las corridas de menos de 1 s se repitieron 5 veces y se reporta la más rápida.
- Equipo: Apple M5 | Darwin 27.2.0 | Python 3.11.15

## Parejas

| # | Categoría | Origen | Destino | Línea recta (m) | Ruta óptima (m) |
|---|---|---|---|---|---|
| 1 | corta (≤1 km) | 1868025302 | 8763925096 | 912 | 1,673 |
| 2 | corta (≤1 km) | 1874931088 | 1874930944 | 401 | 529 |
| 3 | corta (≤1 km) | 1805595144 | 1671365172 | 694 | 1,628 |
| 4 | corta (≤1 km) | 2921438031 | 8776098865 | 350 | 1,270 |
| 5 | corta (≤1 km) | 4719454133 | 1868025473 | 821 | 2,020 |
| 6 | media (1–5 km) | 1675117107 | 1374438136 | 4,779 | 6,409 |
| 7 | media (1–5 km) | 1377216006 | 1377048817 | 2,171 | 2,706 |
| 8 | media (1–5 km) | 1933148753 | 8755306804 | 4,860 | 7,709 |
| 9 | media (1–5 km) | 12817853569 | 6498127874 | 2,469 | 5,195 |
| 10 | media (1–5 km) | 4612573860 | 1674703549 | 2,934 | 4,411 |
| 11 | larga (>5 km) | 2694241911 | 1969377212 | 14,094 | 17,301 |
| 12 | larga (>5 km) | 1923204920 | 1765611322 | 8,606 | 13,381 |
| 13 | larga (>5 km) | 1674703740 | 12822542167 | 6,899 | 9,008 |
| 14 | larga (>5 km) | 1671386378 | 6538225354 | 8,585 | 8,989 |
| 15 | larga (>5 km) | 1672667666 | 1917598397 | 5,014 | 7,571 |

## Tiempo promedio (ms) por categoría

| Algoritmo | corta (≤1 km) | media (1–5 km) | larga (>5 km) |
|---|---|---|---|
| BFS | 0.16 | 0.81 | 3.02 |
| DFS | 3.73 | 3.95 | 3.09 |
| UCS | 0.87 | 4.40 | 20.83 |
| IDDFS | 4.60 | 57.44 | 1,060.87 |
| Bidireccional | 0.35 | 2.64 | 16.62 |
| Primero el mejor | 0.06 | 0.08 | 0.16 |
| A* | 0.35 | 1.13 | 5.89 |

## Nodos expandidos (promedio) por categoría

| Algoritmo | corta (≤1 km) | media (1–5 km) | larga (>5 km) |
|---|---|---|---|
| BFS | 587 | 2,741 | 9,831 |
| DFS | 10,289 | 10,250 | 8,737 |
| UCS | 507 | 2,485 | 10,843 |
| IDDFS | 13,513 | 168,531 | 3,038,038 |
| Bidireccional | 193 | 1,414 | 7,908 |
| Primero el mejor | 82 | 89 | 169 |
| A* | 171 | 533 | 2,507 |

## Costo de la ruta / costo óptimo (promedio; 1.00 = óptima)

| Algoritmo | corta (≤1 km) | media (1–5 km) | larga (>5 km) |
|---|---|---|---|
| BFS | 1.01 | 1.29 | 1.19 |
| DFS | 242.68 | 70.38 | 22.39 |
| UCS | 1.00 | 1.00 | 1.00 |
| IDDFS | 1.00 | 1.29 | 1.21 |
| Bidireccional | 1.00 | 1.00 | 1.00 |
| Primero el mejor | 1.10 | 1.19 | 1.28 |
| A* | 1.00 | 1.00 | 1.00 |

## Detalle de las 105 corridas

| Pareja | Categoría | Algoritmo | Tiempo (ms) | Costo (m) | × óptimo | Nodos en ruta | Nodos expandidos |
|---|---|---|---|---|---|---|---|
| 1 | corta (≤1 km) | BFS | 0.32 | 1,747 | 1.04 | 29 | 1,140 |
| 1 | corta (≤1 km) | DFS | 1.87 | 321,319 | 192.08 | 2,883 | 5,379 |
| 1 | corta (≤1 km) | UCS | 1.34 | 1,673 | 1.00 | 30 | 803 |
| 1 | corta (≤1 km) | IDDFS | 10.53 | 1,681 | 1.00 | 29 | 30,201 |
| 1 | corta (≤1 km) | Bidireccional | 0.49 | 1,673 | 1.00 | 30 | 285 |
| 1 | corta (≤1 km) | Primero el mejor | 0.04 | 1,681 | 1.00 | 29 | 46 |
| 1 | corta (≤1 km) | A* | 0.51 | 1,673 | 1.00 | 30 | 255 |
| 2 | corta (≤1 km) | BFS | 0.02 | 532 | 1.00 | 9 | 57 |
| 2 | corta (≤1 km) | DFS | 2.82 | 310,607 | 586.86 | 2,809 | 7,886 |
| 2 | corta (≤1 km) | UCS | 0.12 | 529 | 1.00 | 9 | 58 |
| 2 | corta (≤1 km) | IDDFS | 0.13 | 529 | 1.00 | 9 | 366 |
| 2 | corta (≤1 km) | Bidireccional | 0.06 | 529 | 1.00 | 9 | 29 |
| 2 | corta (≤1 km) | Primero el mejor | 0.01 | 530 | 1.00 | 9 | 9 |
| 2 | corta (≤1 km) | A* | 0.04 | 529 | 1.00 | 9 | 17 |
| 3 | corta (≤1 km) | BFS | 0.27 | 1,630 | 1.00 | 26 | 974 |
| 3 | corta (≤1 km) | DFS | 3.65 | 305,125 | 187.45 | 2,693 | 10,097 |
| 3 | corta (≤1 km) | UCS | 1.43 | 1,628 | 1.00 | 26 | 821 |
| 3 | corta (≤1 km) | IDDFS | 7.48 | 1,628 | 1.00 | 26 | 22,595 |
| 3 | corta (≤1 km) | Bidireccional | 0.50 | 1,628 | 1.00 | 26 | 264 |
| 3 | corta (≤1 km) | Primero el mejor | 0.18 | 1,838 | 1.13 | 27 | 257 |
| 3 | corta (≤1 km) | A* | 0.48 | 1,628 | 1.00 | 26 | 218 |
| 4 | corta (≤1 km) | BFS | 0.05 | 1,270 | 1.00 | 22 | 202 |
| 4 | corta (≤1 km) | DFS | 3.71 | 309,410 | 243.71 | 2,744 | 10,133 |
| 4 | corta (≤1 km) | UCS | 0.35 | 1,270 | 1.00 | 22 | 193 |
| 4 | corta (≤1 km) | IDDFS | 1.13 | 1,270 | 1.00 | 22 | 3,438 |
| 4 | corta (≤1 km) | Bidireccional | 0.11 | 1,270 | 1.00 | 22 | 57 |
| 4 | corta (≤1 km) | Primero el mejor | 0.03 | 1,270 | 1.00 | 22 | 43 |
| 4 | corta (≤1 km) | A* | 0.15 | 1,270 | 1.00 | 22 | 67 |
| 5 | corta (≤1 km) | BFS | 0.16 | 2,068 | 1.02 | 23 | 562 |
| 5 | corta (≤1 km) | DFS | 6.62 | 6,629 | 3.28 | 83 | 17,948 |
| 5 | corta (≤1 km) | UCS | 1.09 | 2,020 | 1.00 | 23 | 658 |
| 5 | corta (≤1 km) | IDDFS | 3.72 | 2,020 | 1.00 | 23 | 10,964 |
| 5 | corta (≤1 km) | Bidireccional | 0.58 | 2,020 | 1.00 | 23 | 330 |
| 5 | corta (≤1 km) | Primero el mejor | 0.04 | 2,760 | 1.37 | 28 | 55 |
| 5 | corta (≤1 km) | A* | 0.59 | 2,020 | 1.00 | 23 | 298 |
| 6 | media (1–5 km) | BFS | 1.38 | 7,410 | 1.16 | 55 | 4,672 |
| 6 | media (1–5 km) | DFS | 4.77 | 363,340 | 56.69 | 3,277 | 13,585 |
| 6 | media (1–5 km) | UCS | 5.71 | 6,409 | 1.00 | 91 | 3,420 |
| 6 | media (1–5 km) | IDDFS | 78.57 | 7,405 | 1.16 | 55 | 236,463 |
| 6 | media (1–5 km) | Bidireccional | 3.96 | 6,409 | 1.00 | 91 | 2,136 |
| 6 | media (1–5 km) | Primero el mejor | 0.13 | 8,369 | 1.31 | 97 | 143 |
| 6 | media (1–5 km) | A* | 0.99 | 6,409 | 1.00 | 91 | 488 |
| 7 | media (1–5 km) | BFS | 0.36 | 2,816 | 1.04 | 33 | 1,290 |
| 7 | media (1–5 km) | DFS | 6.34 | 326,660 | 120.70 | 3,041 | 13,628 |
| 7 | media (1–5 km) | UCS | 1.82 | 2,706 | 1.00 | 36 | 1,042 |
| 7 | media (1–5 km) | IDDFS | 21.78 | 2,816 | 1.04 | 33 | 62,472 |
| 7 | media (1–5 km) | Bidireccional | 1.14 | 2,706 | 1.00 | 36 | 644 |
| 7 | media (1–5 km) | Primero el mejor | 0.04 | 2,921 | 1.08 | 37 | 37 |
| 7 | media (1–5 km) | A* | 0.35 | 2,706 | 1.00 | 36 | 168 |
| 8 | media (1–5 km) | BFS | 0.24 | 9,985 | 1.30 | 31 | 787 |
| 8 | media (1–5 km) | DFS | 0.93 | 248,003 | 32.17 | 1,786 | 2,566 |
| 8 | media (1–5 km) | UCS | 3.25 | 7,709 | 1.00 | 40 | 1,539 |
| 8 | media (1–5 km) | IDDFS | 16.32 | 9,993 | 1.30 | 31 | 48,441 |
| 8 | media (1–5 km) | Bidireccional | 1.53 | 7,709 | 1.00 | 40 | 813 |
| 8 | media (1–5 km) | Primero el mejor | 0.06 | 9,540 | 1.24 | 34 | 69 |
| 8 | media (1–5 km) | A* | 0.65 | 7,709 | 1.00 | 40 | 285 |
| 9 | media (1–5 km) | BFS | 0.34 | 5,318 | 1.02 | 33 | 1,220 |
| 9 | media (1–5 km) | DFS | 4.23 | 346,790 | 66.75 | 3,135 | 11,717 |
| 9 | media (1–5 km) | UCS | 5.37 | 5,195 | 1.00 | 34 | 3,119 |
| 9 | media (1–5 km) | IDDFS | 9.26 | 5,318 | 1.02 | 33 | 27,874 |
| 9 | media (1–5 km) | Bidireccional | 2.56 | 5,195 | 1.00 | 34 | 1,391 |
| 9 | media (1–5 km) | Primero el mejor | 0.05 | 5,254 | 1.01 | 34 | 62 |
| 9 | media (1–5 km) | A* | 1.10 | 5,195 | 1.00 | 34 | 530 |
| 10 | media (1–5 km) | BFS | 1.74 | 8,472 | 1.92 | 58 | 5,738 |
| 10 | media (1–5 km) | DFS | 3.48 | 333,452 | 75.60 | 3,027 | 9,754 |
| 10 | media (1–5 km) | UCS | 5.88 | 4,411 | 1.00 | 62 | 3,306 |
| 10 | media (1–5 km) | IDDFS | 161.27 | 8,472 | 1.92 | 58 | 467,407 |
| 10 | media (1–5 km) | Bidireccional | 3.99 | 4,411 | 1.00 | 62 | 2,088 |
| 10 | media (1–5 km) | Primero el mejor | 0.12 | 5,771 | 1.31 | 70 | 136 |
| 10 | media (1–5 km) | A* | 2.58 | 4,411 | 1.00 | 62 | 1,196 |
| 11 | larga (>5 km) | BFS | 4.72 | 22,000 | 1.27 | 100 | 14,984 |
| 11 | larga (>5 km) | DFS | 0.88 | 205,478 | 11.88 | 1,862 | 2,516 |
| 11 | larga (>5 km) | UCS | 28.68 | 17,301 | 1.00 | 147 | 14,701 |
| 11 | larga (>5 km) | IDDFS | 3,392.41 | 23,839 | 1.38 | 100 | 9,662,047 |
| 11 | larga (>5 km) | Bidireccional | 29.87 | 17,301 | 1.00 | 147 | 13,999 |
| 11 | larga (>5 km) | Primero el mejor | 0.22 | 24,032 | 1.39 | 178 | 219 |
| 11 | larga (>5 km) | A* | 11.79 | 17,301 | 1.00 | 147 | 5,010 |
| 12 | larga (>5 km) | BFS | 2.94 | 17,809 | 1.33 | 72 | 9,552 |
| 12 | larga (>5 km) | DFS | 1.76 | 335,061 | 25.04 | 2,993 | 4,880 |
| 12 | larga (>5 km) | UCS | 13.67 | 13,381 | 1.00 | 93 | 7,084 |
| 12 | larga (>5 km) | IDDFS | 840.32 | 17,534 | 1.31 | 72 | 2,385,421 |
| 12 | larga (>5 km) | Bidireccional | 12.86 | 13,381 | 1.00 | 93 | 6,016 |
| 12 | larga (>5 km) | Primero el mejor | 0.19 | 15,512 | 1.16 | 84 | 219 |
| 12 | larga (>5 km) | A* | 6.66 | 13,381 | 1.00 | 93 | 2,711 |
| 13 | larga (>5 km) | BFS | 1.91 | 9,089 | 1.01 | 45 | 6,390 |
| 13 | larga (>5 km) | DFS | 4.63 | 205,773 | 22.84 | 1,792 | 13,193 |
| 13 | larga (>5 km) | UCS | 20.86 | 9,008 | 1.00 | 49 | 10,930 |
| 13 | larga (>5 km) | IDDFS | 152.51 | 9,300 | 1.03 | 45 | 455,643 |
| 13 | larga (>5 km) | Bidireccional | 15.50 | 9,008 | 1.00 | 49 | 7,398 |
| 13 | larga (>5 km) | Primero el mejor | 0.15 | 11,801 | 1.31 | 124 | 152 |
| 13 | larga (>5 km) | A* | 7.53 | 9,008 | 1.00 | 49 | 3,233 |
| 14 | larga (>5 km) | BFS | 4.58 | 11,557 | 1.29 | 64 | 15,046 |
| 14 | larga (>5 km) | DFS | 2.30 | 333,511 | 37.10 | 3,003 | 6,553 |
| 14 | larga (>5 km) | UCS | 25.72 | 8,989 | 1.00 | 94 | 13,287 |
| 14 | larga (>5 km) | IDDFS | 897.38 | 11,602 | 1.29 | 64 | 2,624,089 |
| 14 | larga (>5 km) | Bidireccional | 16.80 | 8,989 | 1.00 | 94 | 7,901 |
| 14 | larga (>5 km) | Primero el mejor | 0.13 | 11,431 | 1.27 | 69 | 143 |
| 14 | larga (>5 km) | A* | 1.63 | 8,989 | 1.00 | 94 | 704 |
| 15 | larga (>5 km) | BFS | 0.93 | 7,851 | 1.04 | 43 | 3,183 |
| 15 | larga (>5 km) | DFS | 5.88 | 114,173 | 15.08 | 870 | 16,542 |
| 15 | larga (>5 km) | UCS | 15.22 | 7,571 | 1.00 | 64 | 8,212 |
| 15 | larga (>5 km) | IDDFS | 21.73 | 7,857 | 1.04 | 43 | 62,992 |
| 15 | larga (>5 km) | Bidireccional | 8.05 | 7,571 | 1.00 | 64 | 4,226 |
| 15 | larga (>5 km) | Primero el mejor | 0.10 | 9,716 | 1.28 | 70 | 112 |
| 15 | larga (>5 km) | A* | 1.85 | 7,571 | 1.00 | 64 | 876 |

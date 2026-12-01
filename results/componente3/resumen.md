# Componente 3 — Resultados

- 20 hospitales y centros de salud (OpenStreetMap, ver decisión #10).
- Construcción de la partición de Voronoi: 123.9 ms.
- Búsqueda de la celda (índice espacial): 0.258 ms en promedio.
- Ruta con A*: 1.74 ms en promedio (máximo 5.93 ms).

## Hospitales

| # | Nombre | Tipo | Distancia al nodo (m) | Área de la celda (km²) |
|---|---|---|---|---|
| 0 | CID - Sucursal San Francisco de Asis | hospital | 65.6 | 2.24 |
| 1 | Centro Medico Puerta de Hierro | hospital | 76.8 | 10.08 |
| 2 | Centro de Salud Santa Margarita | unidad pública | 20.5 | 11.23 |
| 3 | Centro de Salud Tesistán | unidad pública | 33.8 | 26.15 |
| 4 | Centro de Salud Zapopan Norte No 1 | hospital | 75.5 | 2.61 |
| 5 | Cruz Verde Santa Lucía | unidad pública | 32.6 | 40.47 |
| 6 | Cruz Verde de Zapopan | hospital | 51.3 | 4.95 |
| 7 | Hospital Angeles del Carmen | hospital | 80.8 | 3.98 |
| 8 | Hospital Dr. Ángel Leaño | hospital | 226.4 | 39.00 |
| 9 | Hospital General de Zapopan (Civil) (Hospitalito) | hospital | 49.4 | 1.14 |
| 10 | Hospital Jardines de Guadalupe | hospital | 23.1 | 17.62 |
| 11 | Hospital Real de San José | hospital | 79.3 | 50.93 |
| 12 | Hospital Regional Dr. Valentín Gómez Farías | hospital | 69.9 | 2.16 |
| 13 | Hospital San Javier | hospital | 77.9 | 3.70 |
| 14 | Hospital San Pío | hospital | 41.7 | 1.34 |
| 15 | Hospital Santa María Chapalita | hospital | 52.4 | 2.07 |
| 16 | Hospital Vallarta | hospital | 54.5 | 2.95 |
| 17 | IMSS Clínica Número 53 | unidad pública | 48.6 | 0.72 |
| 18 | Real San José | hospital | 53.9 | 3.69 |
| 19 | Unidad Médica Familiar ISSSTE - Tuzanía | hospital | 111.1 | 5.40 |

## Ejemplos (las 20 ubicaciones del Componente 1)

| Lugar | Hospital asignado (Voronoi) | Ruta (km) | Tiempo estimado (min) | A* (ms) | ¿Es el más cercano por calle? |
|---|---|---|---|---|---|
| Tec de Monterrey campus Guadalajara | Hospital Real de San José | 4.85 | 5.7 | 4.17 | No: Centro de Salud Santa Margarita (3.7 km) |
| Plaza Galerías Guadalajara | Hospital Jardines de Guadalupe | 2.35 | 3.4 | 1.00 | Sí |
| Andares | Centro Medico Puerta de Hierro | 1.53 | 1.9 | 0.34 | Sí |
| Estadio Akron | Hospital Jardines de Guadalupe | 6.02 | 9.2 | 2.72 | Sí |
| Universidad Panamericana | Hospital Jardines de Guadalupe | 4.62 | 6.7 | 5.22 | No: Real San José (4.2 km) |
| Bosque Los Colomos | CID - Sucursal San Francisco de Asis | 1.68 | 2.4 | 1.09 | Sí |
| Glorieta Minerva | Hospital Vallarta | 1.23 | 1.5 | 0.58 | Sí |
| Basílica de Zapopan | IMSS Clínica Número 53 | 0.73 | 0.9 | 0.17 | No: Hospital General de Zapopan (Civil) (Hospitalito) (0.7 km) |
| Universidad Autónoma de Guadalajara | Centro Medico Puerta de Hierro | 2.77 | 3.7 | 0.47 | Sí |
| Auditorio Telmex | Cruz Verde de Zapopan | 0.98 | 1.3 | 0.31 | Sí |
| Valle Real | Hospital Real de San José | 5.09 | 6.0 | 4.28 | No: Centro de Salud Santa Margarita (4.0 km) |
| Plaza Pabellón | Centro Medico Puerta de Hierro | 1.40 | 1.6 | 0.26 | Sí |
| Ciudad Granja | Hospital Jardines de Guadalupe | 4.83 | 7.0 | 5.93 | No: Real San José (4.4 km) |
| Puerta de Hierro | Centro Medico Puerta de Hierro | 3.25 | 4.1 | 0.30 | Sí |
| Real Center | Centro de Salud Santa Margarita | 1.53 | 2.5 | 0.32 | Sí |
| Rancho Contento | Hospital Real de San José | 9.23 | 10.2 | 4.37 | Sí |
| Colinas de San Javier | Centro Medico Puerta de Hierro | 2.19 | 2.6 | 0.88 | Sí |
| Plaza Bonita | Hospital Angeles del Carmen | 1.00 | 1.5 | 0.25 | Sí |
| Parque Metropolitano de Guadalajara | Hospital Jardines de Guadalupe | 4.14 | 6.0 | 1.01 | Sí |
| CUCBA (UdeG Las Agujas) | Cruz Verde Santa Lucía | 8.46 | 12.1 | 1.09 | Sí |

## Voronoi contra el hospital más cercano por calle (500 nodos al azar)

- El hospital de la celda es también el más cercano por calle en el **69.0%** de los casos.
- En los 155 casos restantes, la ruta al hospital de la celda es en promedio **816 m** más larga (mediana 1,084 m, máximo 1,954 m).
- Diferencia relativa promedio en esos casos: 24.1%.
- Distancia promedio por calle al hospital asignado: 3.29 km.

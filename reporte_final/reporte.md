# Implementación de una plataforma de planeación de rutas a partir de algoritmos de búsqueda

**Materia:** Algoritmos Avanzados
**Equipo:** Daniel Hernández, Carlos, Max
**Fecha de entrega:** _pendiente_

---

## 1. Descripción de la aplicación desarrollada

Para este proyecto desarrollamos una plataforma de planeación de rutas que trabaja sobre el mapa real de una zona de Guadalajara. La idea es que cualquier persona pueda marcar un punto en el mapa y obtener una ruta para llegar a otro lugar, o bien, en caso de emergencia, la ruta al hospital que le corresponde.

### Zona de trabajo

Elegimos un área de 16 por 16 kilómetros con centro en el Tec de Monterrey campus Guadalajara. Es una zona que conocemos y que mezcla cosas muy distintas: colonias muy densas como las que rodean la Glorieta Minerva o la Basílica de Zapopan, zonas comerciales como Andares y Galerías, y hacia el poniente zonas mucho más abiertas con pocas calles. Esa variedad nos pareció útil para probar los algoritmos en condiciones diferentes. Además, el área es lo bastante grande para tener puntos separados por más de 5 kilómetros, que es lo que pide la evaluación de los algoritmos de búsqueda.

Los datos de las calles los obtuvimos de OpenStreetMap con la librería OSMnx. Tomamos solo las calles por las que puede circular un automóvil, porque el servicio de emergencias está pensado para ir en vehículo. El resultado es un grafo dirigido en el que cada vértice es un cruce o un punto de una calle, y cada arista es un tramo de calle con su sentido de circulación, su longitud, la velocidad estimada y el tiempo que toma recorrerla.

Al revisar el grafo nos dimos cuenta de que, al recortar el mapa en un cuadrado, quedaban calles en las orillas por las que se puede entrar pero no salir, o al revés. Para evitar que el planeador intentara encontrar rutas imposibles, nos quedamos con la parte del grafo en la que desde cualquier punto se puede llegar a cualquier otro (su componente fuertemente conexa más grande). Eso eliminó 507 de los 18,509 vértices originales, menos del 3%, y el grafo final tiene **18,002 vértices y 39,133 aristas**.

### Componentes

La plataforma está formada por tres partes que dependen una de la otra:

1. **Búsqueda del vértice más cercano.** Cuando el usuario marca un punto en el mapa, o cuando tenemos la ubicación de un hospital, lo primero es saber a qué vértice del grafo corresponde. Para hacerlo rápido construimos un árbol KD con todos los vértices.
2. **Planeador de rutas.** Con el vértice de origen y el de destino, el planeador busca una ruta entre ellos. Comparamos siete algoritmos de búsqueda (BFS, DFS, UCS, IDDFS, búsqueda bidireccional, primero el mejor y A*) y elegimos uno para dejarlo por defecto.
3. **Servicio de emergencias.** Ubicamos los hospitales de la zona y dividimos el mapa con un diagrama de Voronoi, de modo que cada hospital tiene su área de influencia. Dado un punto, la aplicación identifica en qué área cae y traza la ruta al hospital correspondiente.

### Interfaz gráfica

Para usar la plataforma construimos una aplicación web con Streamlit y mapas interactivos de Leaflet (con la librería Folium). Se abre en el navegador y tiene tres modos, que se eligen en la barra lateral:

- **Planeador.** El usuario marca el origen y el destino haciendo clic en el mapa, eligiéndolos de una lista de lugares conocidos o buscando una dirección. La ruta se dibuja siguiendo la forma real de las calles, y junto al mapa aparecen la distancia, el tiempo estimado de llegada, el tiempo que tardó el algoritmo y cuántos vértices expandió. En la barra lateral se puede cambiar el algoritmo (A\* por defecto) y elegir si se busca la ruta más corta en distancia o en tiempo. Hay dos opciones extra pensadas para ver cómo trabajan los algoritmos: **mostrar los vértices explorados**, coloreados del morado (los primeros) al amarillo (los últimos), con la opción de **animar la búsqueda** paso a paso; y el **modo comparación**, que corre los siete algoritmos sobre el mismo origen y destino, dibuja todas las rutas con un color por algoritmo y muestra una tabla con la distancia, qué tanto más larga es cada ruta que la óptima, el tiempo de cálculo y los vértices expandidos.
- **Emergencias.** El mapa muestra las zonas de Voronoi coloreadas y los hospitales. Al hacer clic en cualquier punto, la aplicación resalta la zona en la que cae, traza la ruta al hospital correspondiente y muestra su nombre, la distancia y el tiempo estimado de llegada. Además indica si ese hospital es también el más cercano siguiendo las calles.
- **Resultados.** Reúne las gráficas y tablas de los tres experimentos.

El grafo, el árbol KD y la partición de Voronoi se cargan una sola vez al abrir la aplicación (unos segundos); después, cada ruta se calcula en milisegundos.

---

## 2. Resultados de la evaluación del árbol KD

### El problema

Encontrar el vértice más cercano a un punto parece sencillo: basta con medir la distancia a todos los vértices y quedarse con el menor. El problema es que eso hay que hacerlo cada vez que el usuario toca el mapa, y en nuestro caso implica medir 18,002 distancias en cada consulta. En un mapa de una ciudad completa serían cientos de miles, o millones. Un árbol KD organiza los puntos de forma que, en cada consulta, se descarta la mayor parte del mapa sin revisarlo.

### De latitud y longitud a coordenadas planas

Un GPS entrega las posiciones en latitud y longitud, que son ángulos sobre la superficie de la Tierra y no distancias. Si se calcula la distancia "en línea recta" directamente con esos valores, el resultado sale distorsionado. Por ejemplo, en Guadalajara un grado de longitud mide unos 104 km, mientras que un grado de latitud mide unos 111 km. Un árbol KD funciona comparando distancias, así que necesitábamos que esas distancias fueran reales.

Por eso proyectamos el grafo a un sistema de coordenadas plano. Usamos la proyección UTM, que divide el planeta en franjas y "aplana" cada una con una distorsión muy pequeña. Guadalajara cae en la **zona 13 Norte**, y en ese sistema cada punto se representa con dos coordenadas en metros. La distorsión dentro de la zona es menor al 0.1%, así que la distancia en línea recta entre dos puntos proyectados es prácticamente su distancia real.

Cuando llega una posición en latitud y longitud, la transformamos a esa misma proyección antes de buscarla en el árbol. Para dibujar resultados en el mapa hacemos la conversión inversa. Comprobamos la transformación de dos formas:

- Al convertir un punto a UTM y regresarlo a latitud y longitud, obtuvimos el mismo punto.
- La distancia calculada en el plano entre Plaza Galerías y la Basílica de Zapopan difiere menos de 0.5% de la que da la fórmula para distancias sobre una esfera.

### Construcción del árbol

Programamos nuestro propio árbol KD. La construcción va dividiendo el conjunto de puntos a la mitad, alternando entre un corte vertical y uno horizontal. En cada paso el punto que divide es la mediana, para que el árbol quede balanceado. Con 18,002 vértices, el árbol quedó con **15 niveles**, que es el mínimo posible para esa cantidad de puntos.

Para buscar, el árbol baja primero por el lado donde está el punto consultado. Al regresar, solo revisa el otro lado de un corte si ese corte está más cerca que el mejor vértice encontrado hasta ese momento. Si no, sabe que ahí no puede haber nada mejor y descarta toda esa rama.

Para tener una referencia, también medimos el árbol KD de la librería SciPy, que está escrito en C.

| Árbol | Tiempo de construcción |
|---|---|
| Árbol KD propio (promedio de 5 construcciones) | 202 ms |
| Árbol KD propio (mejor construcción) | 184 ms |
| Árbol KD de SciPy (referencia) | 13 ms |

Construir el árbol toma menos de un quinto de segundo y solo se hace una vez, al abrir la aplicación.

### Experimento

Elegimos 20 lugares conocidos repartidos por toda la zona: universidades, plazas comerciales, parques, estadios y glorietas. Obtuvimos sus coordenadas con el geocodificador de OpenStreetMap. Para cada uno buscamos el vértice más cercano de cuatro maneras:

- con nuestro árbol KD;
- con una búsqueda exhaustiva, revisando uno por uno todos los vértices;
- con una búsqueda exhaustiva optimizada con NumPy, que hace todos los cálculos de golpe pero sigue revisando todos los vértices;
- con el árbol KD de SciPy, como referencia.

Como cada búsqueda en el árbol dura microsegundos, medir una sola vez no es confiable: cualquier cosa que haga la computadora en ese momento altera el resultado. Por eso repetimos cada búsqueda cientos de veces y sacamos el promedio. Además hicimos cinco rondas de esas mediciones y nos quedamos con la más rápida, para que el ruido del sistema operativo no se mezclara con el tiempo del algoritmo. Todas las pruebas se hicieron en la misma computadora: una laptop con procesador Intel Core i5-1135G7 y 8 GB de RAM.

### Resultados por coordenada

| # | Lugar | Distancia al vértice (m) | Árbol KD (µs) | Búsqueda exhaustiva (µs) | Veces más rápido |
|---|---|---|---|---|---|
| 1 | Tec de Monterrey campus Guadalajara | 251.6 | 40.1 | 8,227 | 205 |
| 2 | Plaza Galerías Guadalajara | 158.1 | 18.8 | 8,627 | 458 |
| 3 | Andares | 61.5 | 20.7 | 7,466 | 360 |
| 4 | Estadio Akron | 707.9 | 88.3 | 7,629 | 86 |
| 5 | Universidad Panamericana | 103.5 | 34.3 | 10,761 | 314 |
| 6 | Bosque Los Colomos | 231.9 | 43.5 | 6,983 | 160 |
| 7 | Glorieta Minerva | 47.6 | 22.7 | 8,419 | 372 |
| 8 | Basílica de Zapopan | 58.7 | 58.3 | 7,151 | 123 |
| 9 | Universidad Autónoma de Guadalajara | 272.1 | 23.2 | 7,302 | 315 |
| 10 | Auditorio Telmex | 89.6 | 15.8 | 6,569 | 416 |
| 11 | Valle Real | 360.4 | 45.3 | 6,682 | 147 |
| 12 | Plaza Pabellón | 126.7 | 14.8 | 6,518 | 440 |
| 13 | Ciudad Granja | 88.7 | 18.9 | 6,642 | 351 |
| 14 | Puerta de Hierro | 426.6 | 36.7 | 6,551 | 178 |
| 15 | Real Center | 180.9 | 49.2 | 6,498 | 132 |
| 16 | Rancho Contento | 24.1 | 14.2 | 6,532 | 459 |
| 17 | Colinas de San Javier | 91.2 | 25.4 | 6,422 | 253 |
| 18 | Plaza Bonita | 68.1 | 21.3 | 6,471 | 303 |
| 19 | Parque Metropolitano de Guadalajara | 287.8 | 26.4 | 6,499 | 246 |
| 20 | CUCBA (UdeG, Las Agujas) | 282.6 | 12.7 | 6,593 | 521 |

*µs = microsegundos (millonésimas de segundo). 1,000 µs equivalen a 1 milisegundo.*

### Resumen

| Método | Tiempo promedio por búsqueda |
|---|---|
| Árbol KD propio | 31.5 µs |
| Búsqueda exhaustiva | 7,227 µs (unos 7 ms) |
| Búsqueda exhaustiva con NumPy | 325 µs |
| Árbol KD de SciPy (referencia) | 20.5 µs |

![Comparación de tiempos de búsqueda por coordenada](../results/componente1/comparacion.png)

*Figura 1. Tiempo de búsqueda por coordenada con cada método. La escala vertical es logarítmica: cada línea horizontal representa diez veces más tiempo que la anterior.*

![Las 20 coordenadas y su vértice más cercano](../results/componente1/mapa_coordenadas.png)

*Figura 2. En rojo, las 20 coordenadas consultadas; en azul, el vértice más cercano que encontró el árbol en cada caso.*

### Análisis

Lo primero que revisamos fue que los resultados fueran correctos. Los cuatro métodos coincidieron en el vértice encontrado en las 20 coordenadas. También comparamos contra la función que trae OSMnx para esta misma tarea, y coincidió en todos los casos.

**¿Notamos una diferencia importante en los tiempos? Sí, y mucha.** En promedio, el árbol KD fue **229 veces más rápido** que la búsqueda exhaustiva. Según la coordenada, la ventaja va de 86 a 521 veces. La búsqueda exhaustiva tarda unos 7 milisegundos en cada consulta porque siempre tiene que medir la distancia a los 18,002 vértices. El árbol, en cambio, revisa en promedio solo **32 vértices**; el resto lo descarta sin tocarlo.

Siete milisegundos pueden parecer poco, pero la diferencia de fondo es cómo crece cada método. La búsqueda exhaustiva tarda en proporción al número de vértices: un mapa diez veces más grande tarda diez veces más. El árbol KD crece de forma logarítmica: si el mapa tuviera un millón de vértices, el árbol solo necesitaría unos cinco niveles más que ahora y seguiría respondiendo en microsegundos. La búsqueda exhaustiva tardaría casi medio segundo por consulta, algo que ya se notaría al usar la aplicación.

Nos llamó la atención que la versión con NumPy, a pesar de hacer los cálculos en C y de forma vectorizada, fue unas 10 veces más lenta que nuestro árbol escrito en Python puro. Optimizar la forma de hacer los cálculos ayuda, pero no compensa revisar todos los puntos cuando se pueden evitar casi todos. El árbol de SciPy fue más rápido que el nuestro, tanto al construir como al buscar, lo cual era de esperarse por estar escrito en C. Aun así, la diferencia en las búsquedas fue de unos 11 microsegundos, irrelevante para nuestra aplicación.

En cuanto al costo de construir el árbol: 0.2 segundos equivalen más o menos a 28 búsquedas exhaustivas. Es decir, a partir de unas 30 consultas el árbol ya se pagó solo. La aplicación hace muchas más: cada vez que el usuario selecciona un origen o un destino, y cada vez que ubicamos un hospital.

### Un caso interesante: el Estadio Akron

La búsqueda más lenta del árbol fue la del Estadio Akron: 88 microsegundos, casi el triple del promedio, y 90 vértices revisados. También es el lugar que quedó más lejos de su vértice más cercano: 708 metros. Al revisar el mapa vimos por qué. La coordenada que da OpenStreetMap es el centro del estadio, y a su alrededor solo hay estacionamientos y vialidades internas, que no forman parte de la red de calles para autos. Cuando el vértice más cercano está lejos, el árbol no puede descartar tantas ramas, porque muchos cortes quedan dentro del radio de búsqueda, y tiene que revisar más. Aun en ese peor caso fue 86 veces más rápido que la búsqueda exhaustiva.

Este caso también nos dejó una lección para el servicio de emergencias: el vértice más cercano a un lugar no siempre está "en la puerta". Para hospitales grandes con estacionamientos amplios puede quedar a algunos cientos de metros.

### Conclusión del componente

El árbol KD, construido sobre las coordenadas proyectadas, encuentra el vértice correcto en todos los casos y lo hace más de doscientas veces más rápido que revisar todo el mapa. Por eso es el método que usa el resto de la aplicación: el planeador lo usa para convertir los puntos que marca el usuario en vértices del grafo, y el servicio de emergencias para asociar cada hospital con su vértice.

---

## 3. Resultados de la evaluación de algoritmos de búsqueda

### El problema

Una vez que sabemos a qué vértice corresponde el origen y a cuál el destino, hay que encontrar un camino entre ellos siguiendo las calles y respetando su sentido de circulación. Existen muchas formas de recorrer un grafo buscando un vértice, y no todas encuentran la misma ruta ni tardan lo mismo. Para elegir la que usaría nuestra aplicación, programamos siete algoritmos de búsqueda y los comparamos sobre el mismo mapa y las mismas parejas de puntos.

### Los siete algoritmos

Todos los algoritmos los programamos nosotros; no usamos las funciones de rutas de las librerías. Todos reciben el grafo, el vértice de origen y el de destino, y regresan la ruta, su longitud, cuántos vértices tuvieron que expandir y cuánto tardaron. Al ser un grafo dirigido, desde cada vértice solo se avanza por las calles que salen de él en el sentido permitido. Cuando hay dos tramos de calle distintos entre los mismos dos vértices, se usa el más corto.

- **Búsqueda en amplitud (BFS).** Explora por "capas": primero todos los vértices a una calle de distancia del origen, luego los que están a dos, y así sucesivamente. Encuentra la ruta que pasa por **menos tramos de calle**, que no necesariamente es la más corta en metros, porque trata igual una cuadra de 50 m que una avenida de 2 km.
- **Búsqueda en profundidad (DFS).** Avanza siempre por la primera calle que encuentra hasta que ya no puede seguir, y solo entonces regresa a probar otra. Encuentra *alguna* ruta, pero no se preocupa de que sea buena.
- **Búsqueda de costo uniforme (UCS).** Siempre continúa desde el vértice al que se ha llegado recorriendo menos metros. Así garantiza que la primera vez que llega al destino lo hace por la **ruta más corta**. Es el algoritmo de Dijkstra.
- **Búsqueda en profundidad iterativa (IDDFS).** Hace una búsqueda en profundidad que no puede alejarse más de cierto número de calles del origen; si no encuentra el destino, la repite permitiendo una calle más, y así hasta encontrarlo. Igual que BFS, encuentra la ruta con menos tramos de calle, pero usa mucha menos memoria por iteración. A cambio, repite el trabajo de todas las iteraciones anteriores. En un mapa de calles, donde hay muchísimos ciclos (manzanas), la versión "pura" volvería a explorar los mismos vértices por caminos distintos y su tiempo crecería exponencialmente. Por eso, dentro de cada iteración recordamos la menor cantidad de calles con la que llegamos a cada vértice y solo lo volvemos a explorar si llegamos por un camino más corto.
- **Búsqueda bidireccional.** Hace dos búsquedas de costo uniforme al mismo tiempo: una avanza desde el origen y otra retrocede desde el destino (por las calles que *llegan* a cada vértice, ya que el grafo es dirigido). Cuando las dos se encuentran, se une la ruta. Se detiene cuando ya no es posible encontrar una unión mejor que la que tiene, así que también encuentra la ruta más corta.
- **Primero el mejor (greedy).** Siempre continúa desde el vértice que está **más cerca del destino en línea recta**, sin importar cuánto ha recorrido para llegar ahí. Va muy directo, pero se puede meter en caminos que parecen buenos y no lo son.
- **A\*.** Combina las dos ideas anteriores: prioriza el vértice con menor suma de *metros recorridos desde el origen* más *distancia en línea recta que le falta al destino*. Como la línea recta nunca es más larga que el camino por las calles, esa estimación nunca exagera lo que falta y A\* encuentra la ruta más corta, igual que UCS, pero sin perder tiempo explorando en dirección contraria al destino.

La **heurística** de primero el mejor y A\* es la distancia en línea recta sobre la superficie de la Tierra (fórmula de haversine) entre el vértice y el destino.

### Selección de las parejas

Elegimos las 15 parejas al azar entre todos los vértices del grafo, con una semilla fija para poder repetir el experimento. Para cada pareja sorteada medimos la distancia en línea recta entre los dos vértices y la asignamos a su categoría hasta tener cinco en cada una: hasta 1 km, entre 1 y 5 km, y más de 5 km. Como el grafo solo contiene la parte donde desde cualquier vértice se puede llegar a cualquier otro, todas las parejas tienen ruta.

| # | Categoría | Línea recta (m) | Ruta más corta (m) |
|---|---|---|---|
| 1 | ≤ 1 km | 912 | 1,673 |
| 2 | ≤ 1 km | 401 | 529 |
| 3 | ≤ 1 km | 694 | 1,628 |
| 4 | ≤ 1 km | 350 | 1,270 |
| 5 | ≤ 1 km | 821 | 2,020 |
| 6 | 1–5 km | 4,779 | 6,409 |
| 7 | 1–5 km | 2,171 | 2,706 |
| 8 | 1–5 km | 4,860 | 7,709 |
| 9 | 1–5 km | 2,469 | 5,195 |
| 10 | 1–5 km | 2,934 | 4,411 |
| 11 | > 5 km | 14,094 | 17,301 |
| 12 | > 5 km | 8,606 | 13,381 |
| 13 | > 5 km | 6,899 | 9,008 |
| 14 | > 5 km | 8,585 | 8,989 |
| 15 | > 5 km | 5,014 | 7,571 |

Algo que se nota desde aquí: la distancia por calle puede ser mucho mayor que la línea recta. En la pareja 4 los vértices están a 350 m, pero por las calles hay que recorrer 1,270 m, porque los sentidos de circulación obligan a dar la vuelta.

### Experimento

Corrimos los siete algoritmos sobre las 15 parejas: 105 corridas en total. Para cada una registramos el tiempo, la longitud de la ruta, el número de vértices de la ruta y cuántos vértices expandió el algoritmo. Pusimos un límite de 60 segundos por corrida, pensando en que IDDFS o DFS podrían no terminar en las distancias largas; al final ninguna corrida llegó a ese límite. Como muchas búsquedas duran menos de un milisegundo, las que tardaron menos de un segundo se repitieron cinco veces y nos quedamos con la más rápida, igual que en el componente anterior.

Estas pruebas se hicieron en una computadora distinta a la del Componente 1: una laptop con procesador Apple M5 y Python 3.11. Por eso los tiempos de las dos secciones no se deben comparar entre sí.

### Resultados por categoría

**Tiempo promedio (milisegundos)**

| Algoritmo | ≤ 1 km | 1–5 km | > 5 km |
|---|---|---|---|
| BFS | 0.16 | 0.81 | 3.02 |
| DFS | 3.73 | 3.95 | 3.09 |
| UCS | 0.87 | 4.40 | 20.83 |
| IDDFS | 4.60 | 57.44 | 1,060.87 |
| Bidireccional | 0.35 | 2.64 | 16.62 |
| Primero el mejor | 0.06 | 0.08 | 0.16 |
| A\* | 0.35 | 1.13 | 5.89 |

**Vértices expandidos (promedio)**

| Algoritmo | ≤ 1 km | 1–5 km | > 5 km |
|---|---|---|---|
| BFS | 587 | 2,741 | 9,831 |
| DFS | 10,289 | 10,250 | 8,737 |
| UCS | 507 | 2,485 | 10,843 |
| IDDFS | 13,513 | 168,531 | 3,038,038 |
| Bidireccional | 193 | 1,414 | 7,908 |
| Primero el mejor | 82 | 89 | 169 |
| A\* | 171 | 533 | 2,507 |

**Longitud de la ruta comparada con la más corta posible (1.00 = la más corta)**

| Algoritmo | ≤ 1 km | 1–5 km | > 5 km |
|---|---|---|---|
| BFS | 1.01 | 1.29 | 1.19 |
| DFS | 242.68 | 70.38 | 22.39 |
| UCS | 1.00 | 1.00 | 1.00 |
| IDDFS | 1.00 | 1.29 | 1.21 |
| Bidireccional | 1.00 | 1.00 | 1.00 |
| Primero el mejor | 1.10 | 1.19 | 1.28 |
| A\* | 1.00 | 1.00 | 1.00 |

![Tiempo por algoritmo y categoría](../results/componente2/tiempos.png)

*Figura 3. Tiempo promedio de cada algoritmo por categoría de distancia. La escala vertical es logarítmica.*

![Vértices expandidos por algoritmo y categoría](../results/componente2/nodos_expandidos.png)

*Figura 4. Vértices expandidos en promedio. También en escala logarítmica.*

![Calidad de la ruta](../results/componente2/costo_vs_optimo.png)

*Figura 5. Longitud de la ruta encontrada dividida entre la longitud de la ruta más corta. La línea punteada (1) es la ruta óptima.*

### Resultados por pareja

**Tiempo de cada corrida (milisegundos)**

| # | Categoría | BFS | DFS | UCS | IDDFS | Bidireccional | Primero el mejor | A\* |
|---|---|---|---|---|---|---|---|---|
| 1 | ≤ 1 km | 0.32 | 1.87 | 1.34 | 10.53 | 0.49 | 0.04 | 0.51 |
| 2 | ≤ 1 km | 0.02 | 2.82 | 0.12 | 0.13 | 0.06 | 0.01 | 0.04 |
| 3 | ≤ 1 km | 0.27 | 3.65 | 1.43 | 7.48 | 0.50 | 0.18 | 0.48 |
| 4 | ≤ 1 km | 0.05 | 3.71 | 0.35 | 1.13 | 0.11 | 0.03 | 0.15 |
| 5 | ≤ 1 km | 0.16 | 6.62 | 1.09 | 3.72 | 0.58 | 0.04 | 0.59 |
| 6 | 1–5 km | 1.38 | 4.77 | 5.71 | 78.57 | 3.96 | 0.13 | 0.99 |
| 7 | 1–5 km | 0.36 | 6.34 | 1.82 | 21.78 | 1.14 | 0.04 | 0.35 |
| 8 | 1–5 km | 0.24 | 0.93 | 3.25 | 16.32 | 1.53 | 0.06 | 0.65 |
| 9 | 1–5 km | 0.34 | 4.23 | 5.37 | 9.26 | 2.56 | 0.05 | 1.10 |
| 10 | 1–5 km | 1.74 | 3.48 | 5.88 | 161.27 | 3.99 | 0.12 | 2.58 |
| 11 | > 5 km | 4.72 | 0.88 | 28.68 | 3,392.41 | 29.87 | 0.22 | 11.79 |
| 12 | > 5 km | 2.94 | 1.76 | 13.67 | 840.32 | 12.86 | 0.19 | 6.66 |
| 13 | > 5 km | 1.91 | 4.63 | 20.86 | 152.51 | 15.50 | 0.15 | 7.53 |
| 14 | > 5 km | 4.58 | 2.30 | 25.72 | 897.38 | 16.80 | 0.13 | 1.63 |
| 15 | > 5 km | 0.93 | 5.88 | 15.22 | 21.73 | 8.05 | 0.10 | 1.85 |

**Longitud de la ruta encontrada (metros)**

| # | Categoría | BFS | DFS | UCS | IDDFS | Bidireccional | Primero el mejor | A\* |
|---|---|---|---|---|---|---|---|---|
| 1 | ≤ 1 km | 1,747 | 321,319 | 1,673 | 1,681 | 1,673 | 1,681 | 1,673 |
| 2 | ≤ 1 km | 532 | 310,607 | 529 | 529 | 529 | 530 | 529 |
| 3 | ≤ 1 km | 1,630 | 305,125 | 1,628 | 1,628 | 1,628 | 1,838 | 1,628 |
| 4 | ≤ 1 km | 1,270 | 309,410 | 1,270 | 1,270 | 1,270 | 1,270 | 1,270 |
| 5 | ≤ 1 km | 2,068 | 6,629 | 2,020 | 2,020 | 2,020 | 2,760 | 2,020 |
| 6 | 1–5 km | 7,410 | 363,340 | 6,409 | 7,405 | 6,409 | 8,369 | 6,409 |
| 7 | 1–5 km | 2,816 | 326,660 | 2,706 | 2,816 | 2,706 | 2,921 | 2,706 |
| 8 | 1–5 km | 9,985 | 248,003 | 7,709 | 9,993 | 7,709 | 9,540 | 7,709 |
| 9 | 1–5 km | 5,318 | 346,790 | 5,195 | 5,318 | 5,195 | 5,254 | 5,195 |
| 10 | 1–5 km | 8,472 | 333,452 | 4,411 | 8,472 | 4,411 | 5,771 | 4,411 |
| 11 | > 5 km | 22,000 | 205,478 | 17,301 | 23,839 | 17,301 | 24,032 | 17,301 |
| 12 | > 5 km | 17,809 | 335,061 | 13,381 | 17,534 | 13,381 | 15,512 | 13,381 |
| 13 | > 5 km | 9,089 | 205,773 | 9,008 | 9,300 | 9,008 | 11,801 | 9,008 |
| 14 | > 5 km | 11,557 | 333,511 | 8,989 | 11,602 | 8,989 | 11,431 | 8,989 |
| 15 | > 5 km | 7,851 | 114,173 | 7,571 | 7,857 | 7,571 | 9,716 | 7,571 |

**Vértices expandidos**

| # | Categoría | BFS | DFS | UCS | IDDFS | Bidireccional | Primero el mejor | A\* |
|---|---|---|---|---|---|---|---|---|
| 1 | ≤ 1 km | 1,140 | 5,379 | 803 | 30,201 | 285 | 46 | 255 |
| 2 | ≤ 1 km | 57 | 7,886 | 58 | 366 | 29 | 9 | 17 |
| 3 | ≤ 1 km | 974 | 10,097 | 821 | 22,595 | 264 | 257 | 218 |
| 4 | ≤ 1 km | 202 | 10,133 | 193 | 3,438 | 57 | 43 | 67 |
| 5 | ≤ 1 km | 562 | 17,948 | 658 | 10,964 | 330 | 55 | 298 |
| 6 | 1–5 km | 4,672 | 13,585 | 3,420 | 236,463 | 2,136 | 143 | 488 |
| 7 | 1–5 km | 1,290 | 13,628 | 1,042 | 62,472 | 644 | 37 | 168 |
| 8 | 1–5 km | 787 | 2,566 | 1,539 | 48,441 | 813 | 69 | 285 |
| 9 | 1–5 km | 1,220 | 11,717 | 3,119 | 27,874 | 1,391 | 62 | 530 |
| 10 | 1–5 km | 5,738 | 9,754 | 3,306 | 467,407 | 2,088 | 136 | 1,196 |
| 11 | > 5 km | 14,984 | 2,516 | 14,701 | 9,662,047 | 13,999 | 219 | 5,010 |
| 12 | > 5 km | 9,552 | 4,880 | 7,084 | 2,385,421 | 6,016 | 219 | 2,711 |
| 13 | > 5 km | 6,390 | 13,193 | 10,930 | 455,643 | 7,398 | 152 | 3,233 |
| 14 | > 5 km | 15,046 | 6,553 | 13,287 | 2,624,089 | 7,901 | 143 | 704 |
| 15 | > 5 km | 3,183 | 16,542 | 8,212 | 62,992 | 4,226 | 112 | 876 |

![Rutas de cada algoritmo en la pareja más larga](../results/componente2/mapa_rutas.png)

*Figura 6. Pareja 11, la más lejana (14 km en línea recta). UCS, bidireccional y A\* encuentran exactamente la misma ruta (17.3 km). BFS e IDDFS se van por el poniente, donde las calles son más largas y hay menos cruces (unos 22–24 km). Primero el mejor se desvía hacia el oriente persiguiendo la línea recta (24 km). DFS no se muestra porque su ruta recorre 205 km y cubre casi todo el mapa.*

### Análisis

**Calidad de la ruta.** Solo tres algoritmos encontraron siempre la ruta más corta: UCS, bidireccional y A\*. Coincidieron entre sí en las 15 parejas, y también comprobamos en las pruebas automáticas que su resultado es igual al de la función de NetworkX (que solo usamos para verificar, no en la aplicación). Los demás fallan de formas distintas:

- **DFS** es inservible como planeador. Sus rutas midieron entre 3 y 587 veces lo necesario; en 14 de las 15 parejas pasaron de 100 km dentro de un mapa de 16 × 16 km. Es curioso que su tiempo casi no dependa de la distancia (unos 3–4 ms siempre): como no se dirige al destino, lo encuentra más o menos por casualidad después de recorrer buena parte del mapa.
- **BFS e IDDFS** minimizan el número de tramos, no los metros. En distancias cortas casi no se nota, pero en la pareja 10 su ruta fue casi el doble de larga que la óptima (8.5 km contra 4.4 km). En un mapa los tramos tienen longitudes muy distintas, así que contar tramos no es buena medida.
- **Primero el mejor** dio rutas en promedio entre 10% y 28% más largas, y hasta 39% en la pareja 11. Va directo hacia el destino, pero cuando una avenida "apunta" hacia él aunque no llegue bien, la sigue.

**Tiempo.** El más rápido por mucho fue primero el mejor (menos de 0.25 ms en todas las parejas, expandiendo apenas un par de cientos de vértices), justamente porque no se preocupa por la calidad. Entre los tres algoritmos óptimos:

- **UCS** es el más lento: se expande como un círculo alrededor del origen hasta alcanzar el destino, así que en distancias largas revisa buena parte del mapa (10,843 vértices en promedio).
- **La búsqueda bidireccional** fue en promedio 1.9 veces más rápida que UCS. Dos círculos de la mitad del radio cubren menos área que uno completo.
- **A\*** fue en promedio **4.5 veces más rápida que UCS** (hasta 15.7 veces en la pareja 14) y expandió en promedio **5.3 veces menos vértices**. Gracias a la heurística, su búsqueda tiene forma de elipse alargada hacia el destino en lugar de círculo. Fue más rápida que la bidireccional en 12 de las 15 parejas; las otras tres son parejas cortas en las que la diferencia fue de centésimas de milisegundo.

**IDDFS** fue, por mucho, el más lento: en la pareja 11 expandió 9.6 millones de vértices y tardó 3.4 segundos, para terminar con una ruta 38% más larga que la óptima. Cada vez que aumenta el límite repite todo el trabajo anterior, y la ruta de esa pareja pasa por 99 tramos de calle, así que tuvo que hacer 100 iteraciones (límite 0 a 99), cada una más grande que la anterior. IDDFS tiene sentido cuando la memoria es el problema, pero en un mapa de 18 mil vértices la memoria no es una limitación.

### Algoritmo por defecto: A\*

Elegimos **A\*** como algoritmo por defecto del planeador:

1. **Siempre encuentra la ruta más corta**, igual que UCS y la búsqueda bidireccional. Para un planeador de rutas, y en especial para el servicio de emergencias, no es aceptable una ruta 20% o 40% más larga a cambio de unos milisegundos, como pasaría con primero el mejor o BFS.
2. **Es el más rápido de los algoritmos óptimos**: en las distancias largas, que son las que más tardan, promedió 5.9 ms contra 16.6 ms de la bidireccional y 20.8 ms de UCS.
3. **Su ventaja crece con la distancia**, porque la heurística descarta más mapa mientras más lejos esté el destino. Eso lo hace el más adecuado si el mapa crece.
4. Funciona igual si en lugar de metros se busca la ruta **más rápida en tiempo**: basta con dividir la distancia en línea recta entre la velocidad máxima del mapa para que la estimación siga sin exagerar. La interfaz usa esto para dar el tiempo estimado de llegada.

### Conclusión del componente

Elegir un algoritmo de búsqueda es un equilibrio entre la calidad de la ruta y el tiempo. Los algoritmos que no usan el peso de las calles (BFS, DFS e IDDFS) dan rutas peores, y en el caso de IDDFS además lentas. Primero el mejor es rapidísimo pero no es confiable. A\* reúne lo mejor: la misma ruta que UCS en una fracción del tiempo. Por eso es el algoritmo que usa el planeador, y el que usa el servicio de emergencias para llevar a cada persona a su hospital.

---

## 4. Resultados de la evaluación del sistema de emergencias

### El problema

El último componente responde una pregunta concreta: si alguien tiene una emergencia en un punto del mapa, ¿a qué hospital debe ir y por dónde? Para contestarla rápido no conviene calcular la ruta a todos los hospitales cada vez. La idea es dividir el mapa de antemano en "zonas de influencia", una por hospital, de modo que baste con ver en qué zona cae la persona para saber cuál le toca. Esa división es un **diagrama de Voronoi**: cada zona contiene todos los puntos que están más cerca de su hospital que de cualquier otro.

### Hospitales y centros de salud

Obtuvimos los lugares de salud de OpenStreetMap con OSMnx, en la misma área de 16 × 16 km del grafo. La consulta pidió todo lo etiquetado como hospital, clínica o centro de salud y regresó **40 registros**. Muchos no servían para un servicio de emergencias, así que los filtramos con este criterio:

- **Se incluyen** todos los hospitales y las unidades públicas de primer contacto: Centros de Salud, Cruz Verde, IMSS e ISSSTE. Estas unidades atienden urgencias aunque no sean hospitales grandes, y sin ellas el norte y el poniente del mapa quedarían sin cobertura.
- **Se excluyen** los lugares sin nombre, los que OpenStreetMap marca explícitamente como "sin servicio de urgencias", consultorios que no atienden emergencias (un spa, un masajista, un podólogo, una clínica de fisioterapia) y el hospital psiquiátrico, que no atiende urgencias generales.
- **Se quitan duplicados.** En OpenStreetMap un mismo hospital puede aparecer dos veces (por ejemplo, el edificio y el terreno). Consideramos como el mismo lugar los registros con el mismo nombre o a menos de 200 m entre sí.

Muchos hospitales están dibujados como polígonos (el contorno del edificio o del terreno), así que usamos su centro, calculado en las coordenadas planas UTM del Componente 1. Después, con el **árbol KD del Componente 1**, buscamos el vértice del grafo más cercano a cada uno; ese vértice es el destino de las rutas. Quedaron **20 hospitales y centros de salud**:

| # | Nombre | Tipo | Distancia a su vértice (m) | Área de su zona (km²) |
|---|---|---|---|---|
| 0 | CID - Sucursal San Francisco de Asis | Hospital | 66 | 2.24 |
| 1 | Centro Medico Puerta de Hierro | Hospital | 77 | 10.08 |
| 2 | Centro de Salud Santa Margarita | Unidad pública | 20 | 11.23 |
| 3 | Centro de Salud Tesistán | Unidad pública | 34 | 26.15 |
| 4 | Centro de Salud Zapopan Norte No 1 | Hospital | 76 | 2.61 |
| 5 | Cruz Verde Santa Lucía | Unidad pública | 33 | 40.47 |
| 6 | Cruz Verde de Zapopan | Hospital | 51 | 4.95 |
| 7 | Hospital Angeles del Carmen | Hospital | 81 | 3.98 |
| 8 | Hospital Dr. Ángel Leaño | Hospital | 226 | 39.00 |
| 9 | Hospital General de Zapopan (Civil) (Hospitalito) | Hospital | 49 | 1.14 |
| 10 | Hospital Jardines de Guadalupe | Hospital | 23 | 17.62 |
| 11 | Hospital Real de San José | Hospital | 79 | 50.93 |
| 12 | Hospital Regional Dr. Valentín Gómez Farías | Hospital | 70 | 2.16 |
| 13 | Hospital San Javier | Hospital | 78 | 3.70 |
| 14 | Hospital San Pío | Hospital | 42 | 1.34 |
| 15 | Hospital Santa María Chapalita | Hospital | 52 | 2.07 |
| 16 | Hospital Vallarta | Hospital | 54 | 2.95 |
| 17 | IMSS Clínica Número 53 | Unidad pública | 49 | 0.72 |
| 18 | Real San José | Hospital | 54 | 3.69 |
| 19 | Unidad Médica Familiar ISSSTE - Tuzanía | Hospital | 111 | 5.40 |

Casi todos los hospitales quedaron a menos de 100 m de su vértice. La excepción es el Hospital Dr. Ángel Leaño (226 m), que está dentro del campus de la Universidad Autónoma de Guadalajara, rodeado de vialidades internas que no forman parte de la red de calles para autos. Es el mismo efecto que vimos con el Estadio Akron en el Componente 1.

### Partición de Voronoi

Calculamos el diagrama de Voronoi con los 20 hospitales como semillas, **en coordenadas UTM** (metros) y no en latitud y longitud, para que las fronteras entre zonas estén realmente a la misma distancia de los dos hospitales. Cada frontera es la mediatriz entre dos hospitales vecinos. Como el diagrama original se extiende al infinito, recortamos cada zona al contorno del área del mapa (el polígono convexo más pequeño que contiene todos los vértices del grafo). Construir la partición tomó unos **0.1 segundos**, y solo se hace una vez, al abrir la aplicación.

![Partición de Voronoi](../results/componente3/voronoi.png)

*Figura 7. Partición de Voronoi del mapa. Cada color es la zona de influencia de un hospital (cruces rojas, numeradas como en la tabla anterior).*

La figura muestra muy bien cómo están distribuidos los hospitales en la zona. Hacia el oriente, en la parte más urbanizada (Zapopan centro, Chapalita, Providencia), hay muchos hospitales y sus zonas son pequeñas: la del IMSS Clínica 53 mide apenas 0.72 km². Hacia el poniente y el norte, en cambio, hay pocos, y sus zonas son enormes: la del Hospital Real de San José mide 51 km² y la de la Cruz Verde Santa Lucía, 40 km². Una persona en esas zonas tiene en promedio un hospital mucho más lejos.

### Cómo funciona el servicio

Dada una ubicación en latitud y longitud, el servicio hace lo siguiente:

1. **Convierte la ubicación a coordenadas UTM**, con la misma transformación del Componente 1.
2. **Busca la zona de Voronoi que contiene el punto.** Para no revisar las 20 zonas una por una, usamos un índice espacial (un árbol R), que primero descarta las zonas cuyo rectángulo envolvente no contiene el punto. Esta búsqueda tardó en promedio **0.26 ms**.
3. **Obtiene el hospital de esa zona.**
4. **Encuentra el vértice del grafo más cercano a la persona** con el árbol KD.
5. **Calcula la ruta** desde ese vértice hasta el vértice del hospital con el planeador del Componente 2, es decir, con **A\***. En los ejemplos tardó en promedio **1.7 ms**.
6. **Regresa** el hospital, la ruta dibujada sobre las calles, la distancia y el **tiempo estimado de llegada**, calculado con la velocidad de cada calle.

También consideramos dos casos especiales. Si el punto cae fuera del mapa, pero a menos de 500 m del borde, se le asigna el hospital más cercano en línea recta; si está más lejos, la aplicación avisa que la ubicación está fuera del área. Y si por alguna razón no hubiera ruta hacia el hospital de la zona, el servicio prueba con el siguiente hospital más cercano. Como el grafo conserva solo la parte en la que desde cualquier punto se puede llegar a cualquier otro, en la práctica siempre hay ruta.

### Ejemplos

Usamos como ubicaciones de emergencia los mismos 20 lugares del Componente 1. Además de la ruta al hospital de la zona, calculamos cuál es el hospital **realmente** más cercano siguiendo las calles, para ver si el Voronoi acierta:

| Ubicación | Hospital asignado (Voronoi) | Ruta (km) | Llegada estimada (min) | ¿Es el más cercano por calle? |
|---|---|---|---|---|
| Tec de Monterrey campus Guadalajara | Hospital Real de San José | 4.85 | 5.7 | No: Centro de Salud Santa Margarita (3.74 km) |
| Plaza Galerías Guadalajara | Hospital Jardines de Guadalupe | 2.35 | 3.4 | Sí |
| Andares | Centro Medico Puerta de Hierro | 1.53 | 1.9 | Sí |
| Estadio Akron | Hospital Jardines de Guadalupe | 6.02 | 9.2 | Sí |
| Universidad Panamericana | Hospital Jardines de Guadalupe | 4.62 | 6.7 | No: Real San José (4.15 km) |
| Bosque Los Colomos | CID - Sucursal San Francisco de Asis | 1.68 | 2.4 | Sí |
| Glorieta Minerva | Hospital Vallarta | 1.23 | 1.5 | Sí |
| Basílica de Zapopan | IMSS Clínica Número 53 | 0.73 | 0.9 | No: Hospital General de Zapopan (Civil) (Hospitalito) (0.72 km) |
| Universidad Autónoma de Guadalajara | Centro Medico Puerta de Hierro | 2.77 | 3.7 | Sí |
| Auditorio Telmex | Cruz Verde de Zapopan | 0.98 | 1.3 | Sí |
| Valle Real | Hospital Real de San José | 5.09 | 6.0 | No: Centro de Salud Santa Margarita (3.98 km) |
| Plaza Pabellón | Centro Medico Puerta de Hierro | 1.40 | 1.6 | Sí |
| Ciudad Granja | Hospital Jardines de Guadalupe | 4.83 | 7.0 | No: Real San José (4.36 km) |
| Puerta de Hierro | Centro Medico Puerta de Hierro | 3.25 | 4.1 | Sí |
| Real Center | Centro de Salud Santa Margarita | 1.53 | 2.5 | Sí |
| Rancho Contento | Hospital Real de San José | 9.23 | 10.2 | Sí |
| Colinas de San Javier | Centro Medico Puerta de Hierro | 2.19 | 2.6 | Sí |
| Plaza Bonita | Hospital Angeles del Carmen | 1.00 | 1.5 | Sí |
| Parque Metropolitano de Guadalajara | Hospital Jardines de Guadalupe | 4.14 | 6.0 | Sí |
| CUCBA (UdeG Las Agujas) | Cruz Verde Santa Lucía | 8.46 | 12.1 | Sí |

![Rutas de ejemplo](../results/componente3/rutas_ejemplo.png)

*Figura 8. Rutas calculadas por el servicio desde seis de las ubicaciones. Las líneas punteadas son las fronteras de las zonas de Voronoi.*

### Evaluación: ¿el hospital de la zona es el más cercano por calle?

El diagrama de Voronoi reparte el mapa según la distancia **en línea recta**, pero una ambulancia o un auto viaja **por las calles**, respetando sus sentidos. Por eso el hospital de la zona no siempre es el que queda más cerca en la práctica. Para medir qué tanto importa, elegimos al azar 500 vértices del grafo y, para cada uno, comparamos el hospital de su zona contra el hospital más cercano por calle. Para encontrar este último programamos una búsqueda de costo uniforme que parte de la ubicación y se detiene en cuanto llega al primer hospital: como UCS avanza siempre por el camino más corto, el primer hospital que encuentra es el más cercano.

- En el **69%** de los casos el hospital de la zona fue también el más cercano por calle.
- En el 31% restante, la ruta al hospital de la zona fue en promedio **816 m más larga** (24% más), con un máximo de 1.95 km.
- Los desacuerdos no están repartidos por todo el mapa: 113 de los 155 se concentran en tres zonas grandes del poniente y el sur (Hospital Real de San José, Hospital Dr. Ángel Leaño y Hospital Jardines de Guadalupe), donde el Voronoi acertó solo en el 43% de los puntos. Ahí las calles son escasas y las avenidas grandes obligan a dar rodeos, así que un hospital "más cerca en línea recta" puede quedar más lejos por calle. En el resto del mapa acertó en el 86% de los casos.

En los 20 ejemplos pasó lo mismo: 15 de 20 coincidieron. Por ejemplo, desde el Tec de Monterrey el Voronoi asigna el Hospital Real de San José (4.85 km por calle), pero el Centro de Salud Santa Margarita queda a 3.74 km por calle. En la Basílica de Zapopan, en cambio, la diferencia entre el IMSS Clínica 53 y el Hospital General de Zapopan es de apenas unos metros.

### Limitaciones

- **Línea recta contra calle.** Como se vio arriba, el Voronoi es una aproximación. Su ventaja es que responde en una fracción de milisegundo y que la partición se calcula una sola vez. Una alternativa exacta sería un **Voronoi sobre el grafo**: correr una sola búsqueda de costo uniforme desde todos los hospitales a la vez (hacia atrás, por el sentido de las calles) y etiquetar cada vértice con el hospital que llegue primero. En la interfaz mostramos este dato como información adicional.
- **Efecto de borde.** Solo consideramos los hospitales dentro del área del mapa. Una persona cerca del borde oriente quizá tenga un hospital más cercano en Guadalajara, fuera del área.
- **Calidad de los datos.** Dependemos de lo que está registrado en OpenStreetMap: algunos hospitales pueden faltar y la etiqueta no dice si un lugar atiende urgencias las 24 horas. Por eso tuvimos que definir un criterio a mano.
- **Tiempo estimado.** El tiempo de llegada usa la velocidad de cada calle (el límite registrado o un valor típico según el tipo de calle). No considera tráfico, semáforos ni el hecho de que una ambulancia puede ir más rápido.

### Conclusión del componente

El servicio de emergencias une los tres componentes del proyecto: el árbol KD ubica a la persona y a cada hospital en el grafo, el diagrama de Voronoi decide el hospital en menos de un milisegundo y A\* traza la ruta más corta en unos cuantos milisegundos. Todo el proceso, desde que la persona marca su ubicación hasta tener la ruta, tarda menos de 10 ms. La evaluación nos mostró que la partición en línea recta acierta en siete de cada diez casos, y que cuando falla es sobre todo en las zonas grandes de la periferia, con pocas calles. Para un servicio real sería recomendable hacer la partición sobre la red de calles, y usar el Voronoi como una primera aproximación rápida.

Las pruebas de este componente se hicieron en una laptop con procesador Intel Core Ultra 7 155H, 16 GB de RAM y Python 3.13.

---

## 5. Conclusiones personales

### Daniel Hernández

El proyecto muestra que una plataforma de rutas se sostiene en decisiones de representación que se toman antes de programar cualquier búsqueda, y la primera fase fue precisamente eso: convertir el mapa de OpenStreetMap en un grafo dirigido confiable y en un sistema de coordenadas donde las distancias fueran reales. Proyectar a UTM zona 13N permitió medir en metros con una distorsión menor al 0.1%, y conservar solo la componente fuertemente conexa más grande (18,002 vértices, tras quitar 507) garantizó que cualquier par de puntos tuviera ruta. Ambas decisiones las aprovecharon directamente las fases siguientes: las 15 parejas del Componente 2 no tuvieron que descartarse y el servicio de emergencias siempre encuentra camino al hospital.

El experimento del árbol KD confirma que la complejidad del algoritmo pesa más que la eficiencia de la implementación. Con 15 niveles y revisando en promedio 32 de 18,002 vértices, el árbol propio respondió en 31.5 µs contra 7,227 µs de la búsqueda exhaustiva: 229 veces más rápido, entre 86 y 521 veces según la coordenada, y con el mismo vértice en los 20 casos. La búsqueda exhaustiva con NumPy, a pesar de ejecutarse en C, tardó 325 µs, diez veces más que el árbol escrito en Python, porque sigue revisando todos los puntos. El costo de construcción (unos 0.2 s) se recupera después de unas 30 consultas, y la aplicación hace muchas más. El caso del Estadio Akron (708 m a su vértice, 88 µs) mostró además el límite del método: cuando el vértice más cercano está lejos, el árbol descarta menos ramas, aunque sigue siendo 86 veces más rápido.

Esa base se reutiliza en todo el sistema. El planeador del Componente 2 usa el árbol para convertir cada clic en un vértice, y el Componente 3 lo usa dos veces: para ubicar a los 20 hospitales en el grafo y para ubicar a la persona que pide ayuda. El caso del Akron se repitió con el Hospital Dr. Ángel Leaño, a 226 m de su vértice por estar dentro de un campus. Como el árbol crece de forma logarítmica, la plataforma podría escalar a un mapa con un millón de vértices con solo unos cinco niveles más, mientras que la búsqueda exhaustiva tardaría casi medio segundo por consulta.

### Carlos

La comparación de los siete algoritmos deja claro que, en un mapa real, lo importante es qué optimiza cada búsqueda y no solo qué tan rápido termina. De las 105 corridas, solo UCS, la búsqueda bidireccional y A\* encontraron siempre la ruta más corta, y coincidieron entre sí y con NetworkX en las 15 parejas. BFS e IDDFS minimizan el número de tramos de calle y no los metros, por eso dieron rutas hasta 92% más largas; primero el mejor fue el más rápido (menos de 0.25 ms) pero con rutas hasta 39% más largas; y DFS produjo rutas de 3 a 587 veces la óptima. IDDFS fue además el más lento, con 9.6 millones de vértices expandidos y 3.4 s en la pareja más lejana, porque repite todo el trabajo anterior en cada iteración.

Entre los algoritmos óptimos, A\* fue en promedio 4.5 veces más rápido que UCS (hasta 15.7 veces) y expandió 5.3 veces menos vértices, y en las parejas de más de 5 km promedió 5.9 ms contra 16.6 ms de la bidireccional y 20.8 ms de UCS. Su ventaja crece con la distancia porque la heurística de haversine dirige la búsqueda hacia el destino. Por eso es el algoritmo por defecto. Los resultados también dependieron de detalles de implementación propios del grafo: la búsqueda bidireccional retrocede por las calles que llegan a cada vértice y se detiene cuando ya no puede existir una unión mejor; IDDFS necesitó recordar la menor profundidad alcanzada en cada vértice para terminar en un mapa lleno de ciclos; y A\* puede buscar por tiempo dividiendo la heurística entre la velocidad máxima, para que siga siendo admisible.

La elección de A\* se apoya en las otras dos fases y se valida en la tercera. Recibe sus vértices del árbol KD del Componente 1 y usa la misma distancia haversine con la que se clasificaron las parejas. En el servicio de emergencias traza cada ruta en 1.7 ms en promedio, lo que permite que todo el proceso, del clic a la ruta dibujada, tarde menos de 10 ms. La interfaz muestra la diferencia de forma visual: con los vértices explorados activados, UCS se expande como un círculo alrededor del origen y A\* como una elipse orientada al destino.

### Max

El servicio de emergencias integra los tres componentes en una sola consulta: el árbol KD ubica a la persona y a cada hospital en el grafo, la partición de Voronoi decide el hospital en 0.26 ms y A\* traza la ruta en 1.7 ms en promedio, de modo que todo el proceso tarda menos de 10 ms. Para llegar ahí, la consulta a OpenStreetMap regresó 40 registros, que tras filtrar los lugares sin servicio de urgencias, los duplicados y los registros sin nombre quedaron en 20 hospitales y unidades públicas. Incluir los Centros de Salud, la Cruz Verde, el IMSS y el ISSSTE fue necesario para que el norte y el poniente del mapa tuvieran cobertura.

La partición, calculada en UTM y recortada al contorno del grafo en unos 0.1 s, refleja la distribución real de los servicios de salud: zonas de 0.72 km² en el centro urbano de Zapopan contra zonas de 40 a 51 km² en la periferia. La evaluación sobre 500 puntos al azar mide el alcance de la aproximación. El hospital de la zona fue también el más cercano por calle en el 69% de los casos, y cuando no lo fue, la ruta resultó en promedio 816 m (24%) más larga. Los desacuerdos se concentran en tres zonas grandes de la periferia, donde el acierto baja al 43%, contra 86% en el resto del mapa. La causa es la misma que se observó en el Componente 2: la línea recta subestima la distancia real cuando las calles son escasas y los sentidos de circulación obligan a rodear, igual que en la pareja 4, con 350 m en línea recta y 1,270 m por calle.

El proyecto completo muestra un patrón común a las tres fases: una estructura que reduce el espacio de búsqueda (el árbol KD, la heurística de A\*, la partición de Voronoi) cambia el tiempo de respuesta en órdenes de magnitud, siempre que sus supuestos se cumplan. El Voronoi es la estructura cuyo supuesto, la distancia en línea recta, más se aleja de la realidad del mapa. La mejora natural sería un Voronoi sobre la red de calles, con una sola búsqueda de costo uniforme desde todos los hospitales a la vez, que daría el hospital correcto por calle con un costo de cálculo que se paga una sola vez. La interfaz gráfica reúne estos resultados para el usuario: permite elegir origen y destino, comparar los siete algoritmos, ver la exploración de cada búsqueda y consultar el hospital y la ruta de cualquier punto del mapa.

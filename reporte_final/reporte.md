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

> **Pendiente (Max):** describir la interfaz gráfica: cómo se seleccionan el origen y el destino, cómo se ven las rutas y las regiones de Voronoi, y qué opciones tiene el usuario.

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

> **Pendiente (Carlos).** Esta sección debe incluir:
> - Una descripción breve, sin código, de los siete algoritmos y de la heurística usada en primero el mejor y A*.
> - Cómo se eligieron las 15 parejas de vértices (5 a menos de 1 km, 5 entre 1 y 5 km, 5 a más de 5 km) y cómo se midió la distancia.
> - La tabla de tiempos de los siete algoritmos en cada pareja, más la longitud de la ruta encontrada y los vértices explorados.
> - Gráficas comparativas por categoría de distancia.
> - El análisis y el algoritmo elegido por defecto, con su justificación.

---

## 4. Resultados de la evaluación del sistema de emergencias

> **Pendiente (Max).** Esta sección debe incluir:
> - Cuántos hospitales y centros de salud se encontraron, de dónde se obtuvieron y qué criterio se usó para incluirlos.
> - El mapa con la partición de Voronoi y las áreas de influencia de cada hospital.
> - Ejemplos de ubicaciones con el hospital asignado, la ruta, la distancia y el tiempo estimado.
> - Limitaciones observadas; por ejemplo, el Voronoi usa distancia en línea recta y no distancia por calle.

---

## 5. Conclusiones personales

### Daniel Hernández

Lo que más me gustó de esta primera parte fue ver una estructura de datos que habíamos estudiado en clase funcionando sobre un mapa real. Una cosa es leer que un árbol KD busca en tiempo logarítmico y otra es ver que, de 18 mil vértices, solo revisa 32 para encontrar el correcto. Eso me hizo entender mucho mejor por qué la complejidad importa más que optimizar detalles del código. La versión con NumPy fue el mejor ejemplo: hace los cálculos en C y aun así perdió contra un árbol escrito en Python, simplemente porque hace muchísimo más trabajo.

También aprendí que trabajar con datos reales tiene sus propios problemas, que no aparecen en los ejercicios. Tuve que entender por qué no se puede calcular distancias directamente con latitud y longitud, investigar qué es una proyección UTM y darme cuenta de que el grafo tenía calles sin salida en las orillas que iban a causar problemas en las siguientes fases. Hubo otros problemas más prácticos: el servidor de OpenStreetMap estaba saturado y tuve que buscar servidores alternativos, y la ruta de la carpeta del proyecto era tan larga que Windows no dejaba instalar las librerías. Nada de eso tiene que ver con algoritmos, pero es parte de hacer que un proyecto funcione de verdad.

Por último, como mi fase era la base para mis compañeros, puse mucho cuidado en dejar todo probado y documentado, para que Carlos y Max pudieran usarlo sin tener que entender cada detalle de cómo está hecho.

### Carlos

> _Pendiente._

### Max

> _Pendiente._

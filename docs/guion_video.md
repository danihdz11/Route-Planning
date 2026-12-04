# Guion del video (unos 4 minutos)

Una sola persona graba su pantalla y narra. Entre corchetes va lo que se hace en pantalla.

## Preparación

1. Abrir la aplicación (`streamlit run src/ui/app.py`) y esperar a que cargue el mapa **antes** de grabar.
2. Navegador en pantalla completa (F11), con zoom al 90% si no cabe todo.
3. Recargar la página (F5) para que todo empiece vacío.
4. No hacer scroll con el mouse encima del mapa: eso hace zoom.

## Guion

**1. Introducción** [pantalla inicial]

> Esta es nuestra aplicación de planeación de rutas. Trabaja sobre el mapa real de Zapopan y parte de Guadalajara, un área de 16 por 16 kilómetros alrededor del Tec, con datos de OpenStreetMap. Tiene tres partes, que se eligen aquí a la izquierda: el planeador de rutas, el servicio de emergencias y los resultados de nuestras pruebas.

**2. Ubicar un punto en el mapa** [clic en cualquier punto del mapa]

> Lo primero que hace la aplicación cuando marco un punto es encontrar la calle más cercana, porque las rutas solo pueden ir por calles. Por ejemplo, aquí di clic en medio de una manzana y el punto verde quedó como origen. Esa búsqueda se hace con una estructura de datos que encuentra el punto más cercano entre los 18 mil cruces del mapa en microsegundos.

**3. Calcular una ruta** [elegir en Origen "Estadio Akron" y en Destino "Basílica de Zapopan"]

> Además de dar clic, puedo elegir lugares de esta lista. Voy a ir del Estadio Akron a la Basílica de Zapopan. La ruta aparece en azul siguiendo las calles y respetando su sentido. A la derecha se ve la distancia, el tiempo estimado de llegada, cuánto tardó en calcularse y cuántos puntos del mapa tuvo que revisar.

[cambiar "Optimizar por" a Tiempo y luego regresarlo a Distancia]

> También puedo pedirle la ruta más rápida en lugar de la más corta; a veces conviene irse por una avenida aunque sea más larga.

**4. Comparar los algoritmos** [activar "Comparar los 7 algoritmos" y bajar a la tabla]

> La aplicación puede resolver la ruta con siete métodos de búsqueda distintos. Si activo la comparación, dibuja la ruta de cada uno con un color. En la tabla se ve que tres de ellos llegan a la misma ruta, la más corta, y que otros dan rutas más largas. Uno de ellos da una ruta de más de 300 kilómetros dentro de un mapa de 16, por eso está oculto en el mapa. El que dejamos por defecto, A estrella, es el que da la ruta más corta en menos tiempo.

**5. Ver cómo busca** [desactivar la comparación; activar "Mostrar nodos explorados"]

> Con esta opción se ven los puntos que revisó el algoritmo para encontrar la ruta: los morados son los primeros y los amarillos los últimos. Se nota que no revisa todo el mapa, sino que avanza hacia el destino.

[activar "Animar la exploración" y dejar que corra unos segundos]

> Y aquí se ve paso a paso, como si fuera una animación.

[cambiar el algoritmo a UCS, con la animación activa]

> Si cambio a otro algoritmo, por ejemplo UCS, se ve que se expande como un círculo en todas direcciones y revisa muchos más puntos para llegar al mismo resultado.

[regresar el algoritmo a A* y desactivar las dos casillas]

**6. Servicio de emergencias** [cambiar a "Servicio de emergencias"]

> La segunda parte es el servicio de emergencias. Ubicamos 20 hospitales y centros de salud en la zona, que son los puntos rojos, y dividimos el mapa en regiones: cada color es el área que le toca a un hospital, es decir, los puntos que están más cerca de ese hospital que de cualquier otro.

[clic en un punto de la zona centro, cerca de Zapopan]

> Si alguien tiene una emergencia aquí, la aplicación identifica en qué región está, la resalta con la línea punteada, y traza la ruta al hospital que le corresponde. A la derecha aparece el nombre del hospital, la distancia y el tiempo estimado de llegada.

[clic en un punto del poniente, por ejemplo cerca del Tec]

> En las zonas de las orillas los hospitales están más lejos y las regiones son mucho más grandes. Aquí la ruta es más larga.

[señalar "Comparación por calle"]

> Algo que encontramos es que las regiones se trazan en línea recta, pero los coches van por las calles. Por eso a veces hay otro hospital que queda más cerca manejando, y la aplicación lo indica aquí abajo.

[elegir "Glorieta Minerva" en la lista de Ubicación]

> También se puede elegir un lugar de la lista. Desde la Glorieta Minerva le toca el Hospital Vallarta, a poco más de un kilómetro.

**7. Resultados** [cambiar a "Resultados" y pasar por las tres pestañas]

> Por último, en esta sección están las gráficas de las pruebas que hicimos: cuánto más rápido es encontrar el punto más cercano con nuestra estructura que revisando todos los puntos, la comparación de tiempos de los siete algoritmos, y el mapa con las regiones de todos los hospitales.

**8. Cierre**

> Y esa es nuestra aplicación: permite planear rutas entre cualquier par de puntos del mapa y encontrar el hospital más cercano en caso de emergencia, todo en unos cuantos milisegundos. Gracias.

Link del video: _pendiente (ponerlo también en el README)._

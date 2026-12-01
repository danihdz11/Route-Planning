# Guion del video (3–4 min)

Antes de grabar: `streamlit run src/ui/app.py`, esperar a que cargue el grafo y poner el navegador en pantalla completa. Grabar con OBS (o la grabadora de Windows: Win + Alt + R).

| Tiempo | Quién | Qué se muestra | Qué se dice (idea) |
|---|---|---|---|
| 0:00–0:20 | Todos | Pantalla inicial de la app | Presentación del equipo y de la zona: 16 × 16 km alrededor del Tec campus Guadalajara, datos de OpenStreetMap, 18 mil vértices. |
| 0:20–1:00 | Daniel | Modo **Planeador**: clic en el mapa para el origen | Al hacer clic, el árbol KD encuentra el vértice más cercano en microsegundos. Pestaña **Resultados → Componente 1**: gráfica KD vs. búsqueda exhaustiva. |
| 1:00–2:00 | Carlos | Clic en el destino → ruta A*. Activar **7×** | Muestra distancia, llegada, tiempo de cálculo. En comparación: las 7 rutas en colores y la tabla (UCS, bidireccional y A* dan la misma; DFS da cientos de km). Activar **Mostrar nodos explorados** con A* y luego con UCS: se ve la elipse contra el círculo. Activar **Animar la búsqueda**. |
| 2:00–3:10 | Max | Modo **Emergencias** | Las regiones de Voronoi, una por hospital. Hacer clic en 3–4 puntos (centro, poniente, norte): se resalta la región, aparece el hospital, la ruta y el tiempo de llegada. Abrir "¿Es el hospital más cercano por calle?" en un punto del poniente para mostrar la limitación. Elegir "Tec de Monterrey" en la lista de ejemplo. |
| 3:10–3:30 | Todos | Pestaña **Resultados → Componente 3** | Cierre: los tres componentes juntos, de clic a ruta en menos de 10 ms. |

Link del video: _pendiente (ponerlo también en el README)._

# Route-Planning — Planeación de rutas con algoritmos de búsqueda

Plataforma en **Python** que, a partir de datos reales de OpenStreetMap (vía OSMnx), permite:

1. Encontrar de forma eficiente el vértice del grafo más cercano a una coordenada GPS (árbol KD).
2. Planear rutas entre dos puntos comparando 7 algoritmos de búsqueda.
3. Calcular la ruta al hospital más cercano usando una partición de Voronoi.
4. (Extra) Interfaz gráfica para seleccionar orígenes/destinos y visualizar Voronoi.

## Equipo y orden de trabajo

| Orden | Integrante | Fase | Documento |
|-------|-----------|------|-----------|
| 1 | Daniel | Fase 1: base del proyecto + Componente 1 (árbol KD) | [docs/fase1_daniel.md](docs/fase1_daniel.md) |
| 2 | Carlos | Fase 2: Componente 2 (planeador de rutas) | [docs/fase2_carlos.md](docs/fase2_carlos.md) |
| 3 | Max | Fase 3: Componente 3 (emergencias + Voronoi) + interfaz + video | [docs/fase3_max.md](docs/fase3_max.md) |

## Documentación

- [requerimientos.md](docs/requerimientos.md): todo lo que el proyecto **debe** tener según las instrucciones (checklist de entrega).
- [division_de_tareas.md](docs/division_de_tareas.md): resumen de la división, dependencias entre fases y criterios de entrega entre integrantes.
- [fase1_daniel.md](docs/fase1_daniel.md): tareas detalladas de Daniel.
- [fase2_carlos.md](docs/fase2_carlos.md): tareas detalladas de Carlos.
- [fase3_max.md](docs/fase3_max.md): tareas detalladas de Max.
- [arquitectura.md](docs/arquitectura.md): estructura de carpetas, módulos y las interfaces (funciones/clases) que cada fase le entrega a la siguiente.
- [entorno_y_convenciones.md](docs/entorno_y_convenciones.md): instalación, dependencias, flujo de Git y estilo de código.
- [decisiones_tecnicas.md](docs/decisiones_tecnicas.md): registro de decisiones (ciudad elegida, métrica de distancia, algoritmo por defecto, etc.).

"""Interfaz gráfica: planeador de rutas, servicio de emergencias y resultados.

Ejecutar desde la raíz del repo:
    streamlit run src/ui/app.py
"""

from __future__ import annotations

import sys
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:  # Streamlit solo agrega src/ui/ al path
    sys.path.insert(0, str(ROOT))

import folium  # noqa: E402
import matplotlib  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402
from folium.plugins import TimestampedGeoJson  # noqa: E402
from streamlit_folium import st_folium  # noqa: E402

from src import config  # noqa: E402
from src.emergency import EmergencyService, load_hospitals, load_voronoi  # noqa: E402
from src.emergency.service import OutsideMapError  # noqa: E402
from src.graph_loader import load_graph  # noqa: E402
from src.nearest import NearestNodeFinder  # noqa: E402
from src.planner import DEFAULT_ALGORITHM, RoutePlanner  # noqa: E402
from src.search import ALGORITHM_NAMES, ALGORITHMS  # noqa: E402
from src.search.base import path_cost  # noqa: E402

ALGO_COLORS = {
    "bfs": "#1f77b4", "dfs": "#7f7f7f", "ucs": "#2ca02c", "iddfs": "#9467bd",
    "bidirectional": "#ff7f0e", "greedy": "#d62728", "astar": "#17becf",
}
CELL_COLORS = [matplotlib.colors.to_hex(c) for c in matplotlib.colormaps["tab20"].colors]
EXPLORED_CMAP = matplotlib.colormaps["plasma"]
MAX_EXPLORED_POINTS = 2500
ANIMATION_FRAMES = 40
COMPARE_TIMEOUT_S = 20.0
WEIGHTS = {"Distancia más corta (m)": "length", "Tiempo más corto (s)": "travel_time"}

st.set_page_config(page_title="Rutas y emergencias · Zapopan", page_icon="🗺️", layout="wide")
st.markdown("""
<style>
  .block-container {padding-top: 1.6rem; padding-bottom: 1rem;}
  div[data-testid="stMetric"] {background: rgba(127,127,127,.08); border-radius: 10px;
                               padding: .5rem .8rem;}
  .hosp-card {border-left: 6px solid #e63946; padding: .6rem .9rem; border-radius: 8px;
              background: rgba(230,57,70,.08); margin-bottom: .6rem;}
  .hosp-card h4 {margin: 0 0 .2rem 0;}
</style>
""", unsafe_allow_html=True)


# --- Carga (una sola vez) ---------------------------------------------------------------

@st.cache_resource(show_spinner="Cargando el grafo, el árbol KD y el Voronoi…")
def load_all() -> SimpleNamespace:
    G, G_proj = load_graph(), load_graph(projected=True)
    finder = NearestNodeFinder(G_proj)
    planner = RoutePlanner(G, finder)
    hospitals = load_hospitals(G, finder)
    voronoi = load_voronoi(hospitals, finder)
    service = EmergencyService(G, finder, planner, hospitals, voronoi)
    places = pd.read_csv(config.COORDS_C1_PATH)
    return SimpleNamespace(
        G=G, finder=finder, planner=planner, hospitals=hospitals, service=service,
        voronoi_ll=voronoi.to_crs("EPSG:4326"), places=places,
        place_coords={r.nombre: (r.lat, r.lon) for r in places.itertuples()},
        n_nodes=G.number_of_nodes(), n_edges=G.number_of_edges(),
    )


@st.cache_data(max_entries=128, show_spinner=False)
def compute_route(origin: int, dest: int, algorithm: str, weight: str, record: bool):
    return load_all().planner.route(origin, dest, algorithm=algorithm, weight=weight,
                                    record=record, timeout=COMPARE_TIMEOUT_S)


@st.cache_data(max_entries=128, show_spinner=False)
def route_coords(path: tuple[int, ...]) -> list[tuple[float, float]]:
    return load_all().planner.path_coords(list(path))


# --- Utilidades -------------------------------------------------------------------------

def length_of(path: list[int]) -> float:
    """Longitud en metros de una ruta (aunque se haya optimizado por tiempo)."""
    return path_cost(load_all().G, path, "length") if len(path) > 1 else 0.0


def fmt_km(m: float) -> str:
    return f"{m / 1000:.2f} km" if m >= 1000 else f"{m:.0f} m"


def fmt_eta(s: float) -> str:
    return f"{s / 60:.1f} min" if s >= 60 else f"{s:.0f} s"


def fmt_ms(s: float) -> str:
    return f"{s * 1e3:.2f} ms"


def base_map(location=config.CENTER_POINT, zoom=12) -> folium.Map:
    m = folium.Map(location=location, zoom_start=zoom, control_scale=True, tiles=None)
    folium.TileLayer("OpenStreetMap", name="Calles").add_to(m)
    folium.TileLayer("Esri.WorldImagery", name="Satélite", show=False).add_to(m)
    return m


def add_voronoi(m, data, highlight: int | None = None, show=True) -> None:
    layer = folium.FeatureGroup(name="Regiones de Voronoi", show=show)
    for cell in data.voronoi_ll.itertuples():
        hot = cell.hospital_id == highlight
        folium.GeoJson(
            cell.geometry.__geo_interface__,
            style_function=lambda _, c=CELL_COLORS[cell.hospital_id % 20], hot=hot: {
                "fillColor": c, "color": "#e63946" if hot else "#444",
                "weight": 4 if hot else 1, "fillOpacity": 0.45 if hot else 0.22},
            tooltip=f"Región de {cell.name} · {cell.area_km2} km²",
        ).add_to(layer)
    layer.add_to(m)


def add_hospitals(m, data, highlight: int | None = None) -> None:
    layer = folium.FeatureGroup(name="Hospitales")
    for h in data.hospitals.itertuples():
        hot = h.hospital_id == highlight
        folium.Marker(
            (h.lat, h.lon), tooltip=f"{h.name} ({h.tipo})",
            icon=folium.Icon(color="darkred" if hot else "red", icon="plus", prefix="fa"),
        ).add_to(layer)
    layer.add_to(m)


def add_explored(m, G, explored: list[int], animate: bool) -> None:
    """Nodos que expandió el algoritmo, coloreados por orden (amarillo = al final)."""
    step = max(1, len(explored) // MAX_EXPLORED_POINTS)
    sample = explored[::step]
    n = len(sample)
    if animate:
        start = datetime(2025, 1, 1)
        per_frame = max(1, n // ANIMATION_FRAMES)
        features = []
        for i, node in enumerate(sample):
            frame = i // per_frame
            features.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [G.nodes[node]["x"], G.nodes[node]["y"]]},
                "properties": {
                    "time": (start + timedelta(seconds=frame)).isoformat(),
                    "icon": "circle",
                    "iconstyle": {"fillColor": matplotlib.colors.to_hex(EXPLORED_CMAP(i / max(n, 1))),
                                  "fillOpacity": 0.85, "stroke": False, "radius": 3},
                },
            })
        TimestampedGeoJson(
            {"type": "FeatureCollection", "features": features}, period="PT1S",
            transition_time=120, auto_play=True, loop=False, add_last_point=False,
            duration=None, date_options="ss", time_slider_drag_update=True,
        ).add_to(m)
        return
    layer = folium.FeatureGroup(name=f"Nodos explorados ({len(explored):,})")
    for i, node in enumerate(sample):
        folium.CircleMarker(
            (G.nodes[node]["y"], G.nodes[node]["x"]), radius=2, stroke=False, fill=True,
            fill_color=matplotlib.colors.to_hex(EXPLORED_CMAP(i / max(n, 1))), fill_opacity=0.75,
        ).add_to(layer)
    layer.add_to(m)


def handle_click(ret, key: str):
    """Regresa (lat, lon) si hubo un clic nuevo en el mapa `key`."""
    click = (ret or {}).get("last_clicked")
    if not click:
        return None
    point = (round(click["lat"], 6), round(click["lng"], 6))
    if st.session_state.get(f"seen_{key}") == point:
        return None
    st.session_state[f"seen_{key}"] = point
    return point


def geocode(query: str):
    import osmnx as ox
    try:
        return ox.geocode(f"{query}, Zapopan, Jalisco, México")
    except Exception:  # noqa: BLE001 - Nominatim lanza distintos errores
        try:
            return ox.geocode(query)
        except Exception:  # noqa: BLE001
            return None


# --- Sidebar ------------------------------------------------------------------------------

data = load_all()
state = st.session_state
state.setdefault("origin", None)
state.setdefault("dest", None)
state.setdefault("pick", "Origen")
state.setdefault("emergency_point", None)

with st.sidebar:
    st.title("🗺️ Rutas Zapopan")
    st.caption("Plataforma de planeación de rutas con algoritmos de búsqueda sobre el mapa "
               "real de Zapopan / Guadalajara (OpenStreetMap).")
    mode = st.segmented_control("Modo", ["🧭 Planeador", "🚑 Emergencias", "📊 Resultados"],
                                default="🧭 Planeador", label_visibility="collapsed") or "🧭 Planeador"
    st.divider()
    if mode != "📊 Resultados":
        algo_keys = list(ALGORITHMS)
        algorithm = st.selectbox("Algoritmo de búsqueda", algo_keys,
                                 index=algo_keys.index(DEFAULT_ALGORITHM),
                                 format_func=lambda a: ALGORITHM_NAMES[a] + (" (por defecto)" if a == DEFAULT_ALGORITHM else ""))
        weight = WEIGHTS[st.radio("Optimizar", list(WEIGHTS))]
        show_explored = st.toggle("Mostrar nodos explorados", value=False,
                                  help="Dibuja los vértices que expandió el algoritmo, del morado (primeros) al amarillo (últimos).")
        animate = st.toggle("Animar la búsqueda", value=False, disabled=not show_explored,
                            help="Reproduce paso a paso el orden en que el algoritmo exploró el mapa.")
    st.divider()
    st.caption(f"Grafo: **{data.n_nodes:,}** vértices · **{data.n_edges:,}** aristas  \n"
               f"Árbol KD construido en **{data.finder.build_time * 1e3:.0f} ms**  \n"
               f"**{len(data.hospitals)}** hospitales / centros de salud")


# --- Modo: planeador ----------------------------------------------------------------------

def set_from_place(which: str) -> None:
    name = state[f"place_{which}"]
    if name:
        state[which] = data.place_coords[name]


def planner_mode() -> None:
    st.subheader("🧭 Planeador de rutas")
    left, right = st.columns([2.5, 1.5], gap="medium")

    with right:
        st.markdown("**1. Elige origen y destino**")
        state.pick = st.radio("El siguiente clic en el mapa fija el…", ["Origen", "Destino"],
                              index=["Origen", "Destino"].index(state.pick), horizontal=True)
        names = list(data.place_coords)
        st.selectbox("…o elige un lugar como origen", names, key="place_origin", index=None,
                     placeholder="Lugar conocido", on_change=set_from_place, args=("origin",))
        st.selectbox("…y como destino", names, key="place_dest", index=None,
                     placeholder="Lugar conocido", on_change=set_from_place, args=("dest",))
        with st.form("geo", clear_on_submit=False, border=False):
            q = st.text_input("…o busca una dirección", placeholder="p. ej. Plaza Andares")
            target = st.radio("Usarla como", ["Origen", "Destino"], horizontal=True,
                              label_visibility="collapsed")
            if st.form_submit_button("🔎 Buscar") and q:
                found = geocode(q)
                if found:
                    state["origin" if target == "Origen" else "dest"] = found
                else:
                    st.warning("No encontré esa dirección.")
        c1, c2, c3 = st.columns(3)
        if c1.button("⇅", help="Intercambiar origen y destino", use_container_width=True):
            state.origin, state.dest = state.dest, state.origin
        if c2.button("🗑️", help="Limpiar", use_container_width=True):
            state.origin = state.dest = None
        compare = c3.toggle("7×", help="Comparar los 7 algoritmos")

    result = results = None
    if state.origin and state.dest:
        o = data.planner.to_node(state.origin)
        d = data.planner.to_node(state.dest)
        if compare:
            with st.spinner("Corriendo los 7 algoritmos…"):
                results = {a: compute_route(o, d, a, weight, show_explored and a == algorithm)
                           for a in ALGORITHMS}
            result = results[algorithm]
        else:
            result = compute_route(o, d, algorithm, weight, show_explored)

    with left:
        center = config.CENTER_POINT
        m = base_map(center, 12)
        if result and result.found:
            if show_explored and result.explored_order:
                add_explored(m, data.G, result.explored_order, animate)
            if results:
                for a, r in results.items():
                    if r.found:
                        folium.PolyLine(
                            route_coords(tuple(r.path)), color=ALGO_COLORS[a],
                            weight=7 if a == algorithm else 4, opacity=0.9 if a != "dfs" else 0.35,
                            tooltip=f"{ALGORITHM_NAMES[a]}: {fmt_km(length_of(r.path))}",
                        ).add_to(folium.FeatureGroup(name=ALGORITHM_NAMES[a], show=a != "dfs").add_to(m))
            else:
                folium.PolyLine(route_coords(tuple(result.path)), color="#1d3557", weight=7,
                                opacity=0.85, tooltip=ALGORITHM_NAMES[algorithm]).add_to(m)
            lats, lons = zip(*route_coords(tuple(result.path)))
            m.fit_bounds([(min(lats), min(lons)), (max(lats), max(lons))], padding=(30, 30))
        if state.origin:
            folium.Marker(state.origin, tooltip="Origen",
                          icon=folium.Icon(color="green", icon="play", prefix="fa")).add_to(m)
        if state.dest:
            folium.Marker(state.dest, tooltip="Destino",
                          icon=folium.Icon(color="black", icon="flag-checkered", prefix="fa")).add_to(m)
        folium.LayerControl(collapsed=True).add_to(m)
        ret = st_folium(m, key="planner_map", height=640, use_container_width=True,
                        returned_objects=["last_clicked"])
        click = handle_click(ret, "planner")
        if click:
            if state.pick == "Origen":
                state.origin, state.pick = click, "Destino"
            else:
                state.dest, state.pick = click, "Origen"
            st.rerun()

    with right:
        st.markdown("**2. Resultado**")
        if not (state.origin and state.dest):
            st.info("Haz clic en el mapa para marcar el **origen** y después el **destino**.")
            return
        if not result.found:
            st.error("El algoritmo no encontró ruta" + (" (tiempo límite)" if result.timed_out else "") + ".")
            return
        length = length_of(result.path)
        a, b = st.columns(2)
        a.metric("Distancia", fmt_km(length))
        b.metric("Llegada", fmt_eta(data.planner.travel_time(result.path)))
        a.metric("Cómputo", fmt_ms(result.elapsed))
        b.metric("Expandidos", f"{result.nodes_expanded:,}")
        st.caption(f"{ALGORITHM_NAMES[algorithm]} · {result.num_nodes} vértices en la ruta")

    if results:
        best = min(length_of(r.path) for r in results.values() if r.found)
        rows = []
        for a, r in results.items():
            L = length_of(r.path) if r.found else float("nan")
            rows.append({
                "Algoritmo": ALGORITHM_NAMES[a], "Distancia (km)": L / 1000,
                "vs. más corta": L / best, "Tiempo estimado (min)": data.planner.travel_time(r.path) / 60 if r.found else None,
                "Cómputo (ms)": r.elapsed * 1e3, "Nodos expandidos": r.nodes_expanded,
            })
        st.markdown("**Comparación de los 7 algoritmos**")
        st.dataframe(
            pd.DataFrame(rows), hide_index=True, use_container_width=True,
            column_config={
                "Distancia (km)": st.column_config.NumberColumn(format="%.2f"),
                "vs. más corta": st.column_config.ProgressColumn(format="%.2f×", min_value=1, max_value=3),
                "Tiempo estimado (min)": st.column_config.NumberColumn(format="%.1f"),
                "Cómputo (ms)": st.column_config.NumberColumn(format="%.2f"),
                "Nodos expandidos": st.column_config.NumberColumn(format="%d"),
            },
        )
        st.caption("Las líneas del mapa usan los colores de cada algoritmo; DFS está oculto por defecto "
                   "(actívalo en el control de capas, arriba a la derecha).")


# --- Modo: emergencias --------------------------------------------------------------------

def set_emergency_place() -> None:
    name = state["place_emergency"]
    if name:
        state.emergency_point = data.place_coords[name]


def emergency_mode() -> None:
    st.subheader("🚑 Servicio de emergencias")
    left, right = st.columns([2.5, 1.5], gap="medium")
    info = None
    error = None
    if state.emergency_point:
        try:
            info = data.service.nearest_hospital_route(*state.emergency_point, algorithm=algorithm,
                                                       weight=weight, record=show_explored)
        except OutsideMapError as e:
            error = str(e)

    with left:
        m = base_map(config.CENTER_POINT, 12)
        hid = info["hospital"]["hospital_id"] if info else None
        add_voronoi(m, data, highlight=hid)
        if info:
            if show_explored and info["result"].explored_order:
                add_explored(m, data.G, info["result"].explored_order, animate)
            folium.PolyLine(info["coords"], color="#1d3557", weight=7, opacity=0.9,
                            tooltip=f"{fmt_km(info['distance_m'])} · {fmt_eta(info['eta_s'])}").add_to(m)
            lats, lons = zip(*(info["coords"] + [state.emergency_point]))
            m.fit_bounds([(min(lats), min(lons)), (max(lats), max(lons))], padding=(40, 40))
        else:
            minx, miny, maxx, maxy = data.voronoi_ll.total_bounds
            m.fit_bounds([(miny, minx), (maxy, maxx)])
        add_hospitals(m, data, highlight=hid)
        if state.emergency_point:
            folium.Marker(state.emergency_point, tooltip="Tu ubicación",
                          icon=folium.Icon(color="blue", icon="user", prefix="fa")).add_to(m)
        folium.LayerControl(collapsed=True).add_to(m)
        ret = st_folium(m, key="emergency_map", height=640, use_container_width=True,
                        returned_objects=["last_clicked"])
        click = handle_click(ret, "emergency")
        if click:
            state.emergency_point = click
            st.rerun()

    with right:
        st.markdown("Haz clic en cualquier punto del mapa (o elige un lugar) y la aplicación "
                    "identifica la **región de Voronoi** en la que cae y traza la ruta a su hospital.")
        st.selectbox("Lugar de ejemplo", list(data.place_coords), key="place_emergency", index=None,
                     placeholder="Elige un lugar", on_change=set_emergency_place)
        if error:
            st.error(error)
        if not info:
            st.info(f"El mapa está dividido en {len(data.hospitals)} regiones, una por hospital.")
            return
        h = info["hospital"]
        st.markdown(f"<div class='hosp-card'><h4>🏥 {h['name']}</h4>"
                    f"<small>{h['tipo'].capitalize()} · región #{h['hospital_id']}</small></div>",
                    unsafe_allow_html=True)
        a, b = st.columns(2)
        a.metric("Distancia", fmt_km(info["distance_m"]))
        b.metric("Llegada", fmt_eta(info["eta_s"]))
        a.metric("Región", fmt_ms(info["lookup_s"]))
        b.metric(f"Ruta ({ALGORITHM_NAMES[algorithm]})", fmt_ms(info["result"].elapsed))
        if not info["inside_map"]:
            st.warning("El punto está un poco fuera del mapa; se usó el hospital más cercano en línea recta.")
        if info["fallback"]:
            st.warning("No había ruta al hospital de la región; se usó el siguiente más cercano.")
        st.caption(f"Vértice de salida a {info['origin_snap_m']:.0f} m del punto marcado.")

        with st.expander("¿Es el hospital más cercano por calle?"):
            best = data.service.nearest_by_network(*state.emergency_point)
            if best["hospital_id"] == h["hospital_id"]:
                st.success("Sí: también es el más cercano siguiendo las calles.")
            else:
                other = data.hospitals.set_index("hospital_id").loc[best["hospital_id"], "name"]
                st.warning(f"No. Por calle, **{other}** queda a {fmt_km(best['cost'])} "
                           f"(contra {fmt_km(info['distance_m'])}). El Voronoi usa distancia en línea "
                           "recta, y los sentidos de las calles pueden alargar la ruta.")
        with st.expander("Lista de hospitales"):
            st.dataframe(data.hospitals[["hospital_id", "name", "tipo", "node_dist_m"]].rename(
                columns={"hospital_id": "#", "name": "Nombre", "tipo": "Tipo",
                         "node_dist_m": "Al vértice (m)"}), hide_index=True, use_container_width=True)


# --- Modo: resultados ---------------------------------------------------------------------

def results_mode() -> None:
    st.subheader("📊 Resultados de los experimentos")
    r = config.RESULTS_DIR
    t1, t2, t3 = st.tabs(["Componente 1 · Árbol KD", "Componente 2 · Algoritmos", "Componente 3 · Emergencias"])
    with t1:
        df = pd.read_csv(r / "componente1" / "tiempos.csv")
        st.image(str(r / "componente1" / "comparacion.png"),
                 caption="Tiempo de búsqueda del vértice más cercano (escala logarítmica)")
        st.dataframe(df, hide_index=True, use_container_width=True)
    with t2:
        c1, c2 = st.columns(2)
        c1.image(str(r / "componente2" / "tiempos.png"), caption="Tiempo promedio por categoría")
        c2.image(str(r / "componente2" / "nodos_expandidos.png"), caption="Nodos expandidos")
        c1.image(str(r / "componente2" / "costo_vs_optimo.png"), caption="Ruta / ruta óptima")
        c2.image(str(r / "componente2" / "mapa_rutas.png"), caption="Rutas en la pareja más larga")
    with t3:
        c1, c2 = st.columns(2)
        c1.image(str(r / "componente3" / "voronoi.png"), caption="Partición de Voronoi")
        c2.image(str(r / "componente3" / "rutas_ejemplo.png"), caption="Rutas de ejemplo")
        ev = pd.read_csv(r / "componente3" / "voronoi_vs_calle.csv")
        st.metric("Coincidencia Voronoi vs. hospital más cercano por calle", f"{ev['coincide'].mean() * 100:.1f}%")
        st.dataframe(pd.read_csv(r / "componente3" / "ejemplos.csv"), hide_index=True, use_container_width=True)


if mode == "🧭 Planeador":
    planner_mode()
elif mode == "🚑 Emergencias":
    emergency_mode()
else:
    results_mode()

"""Interfaz gráfica: planeador de rutas, servicio de emergencias y resultados.

Ejecutar desde la raíz del repo:
    streamlit run src/ui/app.py
"""

from __future__ import annotations

import html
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

# Paleta: un azul para la ruta y colores apagados para todo lo demás.
ROUTE_COLOR = "#1f4e79"
ORIGIN_COLOR = "#2e7d32"
DEST_COLOR = "#1f2328"
HOSPITAL_COLOR = "#c0392b"
ALGO_COLORS = {
    "bfs": "#4c78a8", "dfs": "#9d9d9d", "ucs": "#54a24b", "iddfs": "#b279a2",
    "bidirectional": "#f58518", "greedy": "#e45756", "astar": "#1f4e79",
}
CELL_COLORS = [matplotlib.colors.to_hex(c) for c in matplotlib.colormaps["tab20"].colors]
EXPLORED_CMAP = matplotlib.colormaps["plasma"]
MAX_EXPLORED_POINTS = 2500
ANIMATION_FRAMES = 40
COMPARE_TIMEOUT_S = 20.0
WEIGHTS = {"Distancia": "length", "Tiempo": "travel_time"}
SECTIONS = ["Planeador de rutas", "Servicio de emergencias", "Resultados"]

st.set_page_config(page_title="Rutas Zapopan", layout="wide")
st.markdown("""
<style>
  .block-container {padding-top: 2rem; padding-bottom: 1rem; max-width: 1500px;}
  h1, h2, h3 {font-weight: 600; letter-spacing: -0.01em;}
  .page-title {font-size: 1.45rem; font-weight: 600; margin: 0;}
  .page-sub {color: #6b7280; font-size: .92rem; margin: .15rem 0 1rem 0;}
  .label {font-size: .78rem; font-weight: 600; color: #6b7280; text-transform: uppercase;
          letter-spacing: .04em; margin: .9rem 0 .35rem 0;}
  .stats {display: grid; grid-template-columns: 1fr 1fr; border-top: 1px solid #e5e7eb;}
  .stats div {padding: .55rem .2rem .55rem 0; border-bottom: 1px solid #e5e7eb;}
  .stats span {display: block; font-size: .78rem; color: #6b7280;}
  .stats b {font-size: 1.2rem; font-weight: 600; color: #1f2328;}
  .hosp {border-left: 3px solid #1f4e79; padding: .1rem 0 .1rem .8rem; margin: .4rem 0 .9rem 0;}
  .hosp .name {font-size: 1.1rem; font-weight: 600; line-height: 1.3;}
  .hosp .sub {font-size: .85rem; color: #6b7280;}
  .note {font-size: .85rem; color: #6b7280;}
  section[data-testid="stSidebar"] .note {line-height: 1.6;}
</style>
""", unsafe_allow_html=True)

# Mapa base en escala de grises para que resalten la ruta y las regiones.
MAP_CSS = folium.Element("<style>.tiles-muted {filter: grayscale(.85) contrast(.95) brightness(1.04);}</style>")


# --- Carga (una sola vez) ---------------------------------------------------------------

@st.cache_resource(show_spinner="Cargando el mapa…")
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


def page_header(title: str, subtitle: str) -> None:
    st.markdown(f"<p class='page-title'>{title}</p><p class='page-sub'>{subtitle}</p>",
                unsafe_allow_html=True)


def label(text: str) -> None:
    st.markdown(f"<div class='label'>{text}</div>", unsafe_allow_html=True)


def stats(items: list[tuple[str, str]]) -> None:
    cells = "".join(f"<div><span>{html.escape(k)}</span><b>{html.escape(v)}</b></div>" for k, v in items)
    st.markdown(f"<div class='stats'>{cells}</div>", unsafe_allow_html=True)


def base_map(location=config.CENTER_POINT, zoom=12) -> folium.Map:
    m = folium.Map(location=location, zoom_start=zoom, control_scale=True, tiles=None)
    m.get_root().header.add_child(MAP_CSS)
    folium.TileLayer("OpenStreetMap", name="Mapa", className="tiles-muted").add_to(m)
    folium.TileLayer("OpenStreetMap", name="Mapa a color", show=False).add_to(m)
    folium.TileLayer("Esri.WorldImagery", name="Satélite", show=False).add_to(m)
    return m


def point(m, latlon, color: str, tooltip: str, radius: int = 8) -> None:
    folium.CircleMarker(latlon, radius=radius, color="white", weight=2.5, fill=True,
                        fill_color=color, fill_opacity=1, tooltip=tooltip).add_to(m)


def add_voronoi(m, data, highlight: int | None = None) -> None:
    layer = folium.FeatureGroup(name="Regiones por hospital")
    for cell in data.voronoi_ll.itertuples():
        hot = cell.hospital_id == highlight
        folium.GeoJson(
            cell.geometry.__geo_interface__,
            style_function=lambda _, c=CELL_COLORS[cell.hospital_id % 20], hot=hot: {
                "fillColor": c, "color": ROUTE_COLOR if hot else "#ffffff",
                "weight": 2.5 if hot else 1.5, "dashArray": "6 5" if hot else None,
                "fillOpacity": 0.35 if hot else 0.18},
            tooltip=f"{cell.name} · {cell.area_km2} km²",
        ).add_to(layer)
    layer.add_to(m)


def add_hospitals(m, data, highlight: int | None = None) -> None:
    layer = folium.FeatureGroup(name="Hospitales")
    for h in data.hospitals.itertuples():
        point(layer, (h.lat, h.lon), HOSPITAL_COLOR, h.name, radius=9 if h.hospital_id == highlight else 6)
    layer.add_to(m)


def add_explored(m, G, explored: list[int], animate: bool) -> None:
    """Nodos que expandió el algoritmo, coloreados por orden (amarillo = al final)."""
    step = max(1, len(explored) // MAX_EXPLORED_POINTS)
    sample = explored[::step]
    n = len(sample)
    colors = [matplotlib.colors.to_hex(EXPLORED_CMAP(i / max(n, 1))) for i in range(n)]
    if animate:
        start = datetime(2025, 1, 1)
        per_frame = max(1, n // ANIMATION_FRAMES)
        features = [{
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [G.nodes[node]["x"], G.nodes[node]["y"]]},
            "properties": {
                "time": (start + timedelta(seconds=i // per_frame)).isoformat(),
                "icon": "circle",
                "iconstyle": {"fillColor": colors[i], "fillOpacity": 0.85, "stroke": False, "radius": 3},
            },
        } for i, node in enumerate(sample)]
        TimestampedGeoJson(
            {"type": "FeatureCollection", "features": features}, period="PT1S",
            transition_time=120, auto_play=True, loop=False, add_last_point=False,
            duration=None, date_options="ss", time_slider_drag_update=True,
        ).add_to(m)
        return
    layer = folium.FeatureGroup(name="Nodos explorados")
    for i, node in enumerate(sample):
        folium.CircleMarker(
            (G.nodes[node]["y"], G.nodes[node]["x"]), radius=2, stroke=False, fill=True,
            fill_color=colors[i], fill_opacity=0.75,
        ).add_to(layer)
    layer.add_to(m)


def fit(m, coords: list[tuple[float, float]], padding: int = 30) -> None:
    lats, lons = zip(*coords)
    m.fit_bounds([(min(lats), min(lons)), (max(lats), max(lons))], padding=(padding, padding))


def handle_click(ret, key: str):
    """Regresa (lat, lon) si hubo un clic nuevo en el mapa `key`."""
    click = (ret or {}).get("last_clicked")
    if not click:
        return None
    pt = (round(click["lat"], 6), round(click["lng"], 6))
    if st.session_state.get(f"seen_{key}") == pt:
        return None
    st.session_state[f"seen_{key}"] = pt
    return pt


def geocode(query: str):
    import osmnx as ox
    try:
        return ox.geocode(f"{query}, Zapopan, Jalisco, México")
    except Exception:  # noqa: BLE001 - Nominatim lanza distintos errores
        try:
            return ox.geocode(query)
        except Exception:  # noqa: BLE001
            return None


# --- Barra lateral ------------------------------------------------------------------------

data = load_all()
state = st.session_state
state.setdefault("origin", None)
state.setdefault("dest", None)
state.setdefault("pick", "Origen")
state.setdefault("emergency_point", None)

with st.sidebar:
    st.markdown("<p class='page-title'>Rutas Zapopan</p>"
                "<p class='page-sub'>Planeación de rutas sobre el mapa de Zapopan y Guadalajara.</p>",
                unsafe_allow_html=True)
    section = st.radio("Sección", SECTIONS, label_visibility="collapsed")
    if section != "Resultados":
        label("Búsqueda")
        algo_keys = list(ALGORITHMS)
        algorithm = st.selectbox(
            "Algoritmo", algo_keys, index=algo_keys.index(DEFAULT_ALGORITHM),
            format_func=lambda a: ALGORITHM_NAMES[a] + (" (recomendado)" if a == DEFAULT_ALGORITHM else ""))
        weight = WEIGHTS[st.radio("Optimizar por", list(WEIGHTS), horizontal=True)]
        show_explored = st.checkbox("Mostrar nodos explorados",
                                    help="Vértices que revisó el algoritmo: morado los primeros, amarillo los últimos.")
        animate = st.checkbox("Animar la exploración", disabled=not show_explored)
    st.markdown(
        f"<p class='note' style='margin-top:1.5rem'>{data.n_nodes:,} vértices · {data.n_edges:,} aristas<br>"
        f"{len(data.hospitals)} hospitales y centros de salud<br>Datos: OpenStreetMap</p>",
        unsafe_allow_html=True)


# --- Planeador ----------------------------------------------------------------------------

def set_from_place(which: str) -> None:
    name = state[f"place_{which}"]
    if name:
        state[which] = data.place_coords[name]


def clear_places() -> None:
    state.origin = state.dest = None
    state.place_origin = state.place_dest = None


def swap() -> None:
    state.origin, state.dest = state.dest, state.origin
    state.place_origin, state.place_dest = state.place_dest, state.place_origin


def planner_mode() -> None:
    page_header("Planeador de rutas",
                "Marca un origen y un destino en el mapa, o elígelos de la lista.")
    # Un clic en el mapa reemplaza al lugar elegido en la lista.
    for which in ("origin", "dest"):
        if state.pop(f"_clear_place_{which}", False):
            state[f"place_{which}"] = None

    left, right = st.columns([2.6, 1.2], gap="large")

    with right:
        names = list(data.place_coords)
        st.selectbox("Origen", names, key="place_origin", index=None,
                     placeholder="Lugar o clic en el mapa", on_change=set_from_place, args=("origin",))
        st.selectbox("Destino", names, key="place_dest", index=None,
                     placeholder="Lugar o clic en el mapa", on_change=set_from_place, args=("dest",))
        state.pick = st.radio("El clic en el mapa marca el", ["Origen", "Destino"],
                              index=["Origen", "Destino"].index(state.pick), horizontal=True)
        with st.expander("Buscar una dirección"):
            with st.form("geo", border=False):
                q = st.text_input("Dirección", placeholder="Av. Patria 1201", label_visibility="collapsed")
                target = st.radio("Usar como", ["Origen", "Destino"], horizontal=True)
                if st.form_submit_button("Buscar") and q:
                    found = geocode(q)
                    if found:
                        which = "origin" if target == "Origen" else "dest"
                        state[which] = found
                        state[f"_clear_place_{which}"] = True
                        st.rerun()
                    else:
                        st.warning("No se encontró esa dirección.")
        c1, c2 = st.columns(2)
        c1.button("Intercambiar", on_click=swap, use_container_width=True)
        c2.button("Limpiar", on_click=clear_places, use_container_width=True)
        compare = st.checkbox("Comparar los 7 algoritmos")

    result = results = None
    if state.origin and state.dest:
        o, d = data.planner.to_node(state.origin), data.planner.to_node(state.dest)
        if compare:
            with st.spinner("Calculando las 7 rutas…"):
                results = {a: compute_route(o, d, a, weight, show_explored and a == algorithm)
                           for a in ALGORITHMS}
            result = results[algorithm]
        else:
            result = compute_route(o, d, algorithm, weight, show_explored)

    with left:
        m = base_map(config.CENTER_POINT, 12)
        if result and result.found:
            if show_explored and result.explored_order:
                add_explored(m, data.G, result.explored_order, animate)
            if results:
                for a, r in results.items():
                    if r.found:
                        layer = folium.FeatureGroup(name=ALGORITHM_NAMES[a], show=a != "dfs").add_to(m)
                        folium.PolyLine(route_coords(tuple(r.path)), color=ALGO_COLORS[a],
                                        weight=6 if a == algorithm else 4, opacity=0.85,
                                        tooltip=f"{ALGORITHM_NAMES[a]} · {fmt_km(length_of(r.path))}").add_to(layer)
            else:
                folium.PolyLine(route_coords(tuple(result.path)), color=ROUTE_COLOR, weight=6,
                                opacity=0.9).add_to(m)
            fit(m, route_coords(tuple(result.path)))
        if state.origin:
            point(m, state.origin, ORIGIN_COLOR, "Origen")
        if state.dest:
            point(m, state.dest, DEST_COLOR, "Destino")
        folium.LayerControl(collapsed=True).add_to(m)
        ret = st_folium(m, key="planner_map", height=620, use_container_width=True,
                        returned_objects=["last_clicked"])
        click = handle_click(ret, "planner")
        if click:
            if state.pick == "Origen":
                state.origin, state.pick = click, "Destino"
                state._clear_place_origin = True
            else:
                state.dest, state.pick = click, "Origen"
                state._clear_place_dest = True
            st.rerun()

    with right:
        label("Ruta")
        if not (state.origin and state.dest):
            st.markdown("<p class='note'>Falta marcar el origen y el destino.</p>", unsafe_allow_html=True)
            return
        if not result.found:
            st.error("No se encontró ruta" + (" en el tiempo límite." if result.timed_out else "."))
            return
        stats([
            ("Distancia", fmt_km(length_of(result.path))),
            ("Tiempo estimado", fmt_eta(data.planner.travel_time(result.path))),
            ("Tiempo de cálculo", fmt_ms(result.elapsed)),
            ("Nodos explorados", f"{result.nodes_expanded:,}"),
        ])
        st.markdown(f"<p class='note' style='margin-top:.5rem'>{ALGORITHM_NAMES[algorithm]} · "
                    f"{result.num_nodes} vértices en la ruta</p>", unsafe_allow_html=True)

    if results:
        best = min(length_of(r.path) for r in results.values() if r.found)
        rows = []
        for a, r in results.items():
            dist = length_of(r.path) if r.found else float("nan")
            rows.append({
                "Algoritmo": ALGORITHM_NAMES[a],
                "Distancia (km)": dist / 1000,
                "Respecto a la más corta": dist / best,
                "Tiempo estimado (min)": data.planner.travel_time(r.path) / 60 if r.found else None,
                "Tiempo de cálculo (ms)": r.elapsed * 1e3,
                "Nodos explorados": r.nodes_expanded,
            })
        label("Comparación")
        st.dataframe(
            pd.DataFrame(rows), hide_index=True, use_container_width=True,
            column_config={
                "Distancia (km)": st.column_config.NumberColumn(format="%.2f"),
                "Respecto a la más corta": st.column_config.NumberColumn(format="%.2f×"),
                "Tiempo estimado (min)": st.column_config.NumberColumn(format="%.1f"),
                "Tiempo de cálculo (ms)": st.column_config.NumberColumn(format="%.2f"),
                "Nodos explorados": st.column_config.NumberColumn(format="%d"),
            },
        )
        st.markdown("<p class='note'>La ruta de DFS está oculta en el mapa porque recorre casi toda la ciudad; "
                    "se puede activar desde el control de capas.</p>", unsafe_allow_html=True)


# --- Emergencias --------------------------------------------------------------------------

def set_emergency_place() -> None:
    name = state["place_emergency"]
    if name:
        state.emergency_point = data.place_coords[name]


def emergency_mode() -> None:
    page_header("Servicio de emergencias",
                "El mapa está dividido en una región por hospital. Marca un punto para ver "
                "qué hospital le corresponde y cómo llegar.")
    if state.pop("_clear_place_emergency", False):
        state.place_emergency = None

    info = error = None
    if state.emergency_point:
        try:
            info = data.service.nearest_hospital_route(*state.emergency_point, algorithm=algorithm,
                                                       weight=weight, record=show_explored)
        except OutsideMapError:
            error = "Ese punto está fuera del área del mapa."

    left, right = st.columns([2.6, 1.2], gap="large")
    with left:
        m = base_map(config.CENTER_POINT, 12)
        hid = info["hospital"]["hospital_id"] if info else None
        add_voronoi(m, data, highlight=hid)
        if info:
            if show_explored and info["result"].explored_order:
                add_explored(m, data.G, info["result"].explored_order, animate)
            folium.PolyLine(info["coords"], color=ROUTE_COLOR, weight=6, opacity=0.95).add_to(m)
            fit(m, info["coords"] + [state.emergency_point], padding=40)
        else:
            minx, miny, maxx, maxy = data.voronoi_ll.total_bounds
            m.fit_bounds([(miny, minx), (maxy, maxx)])
        add_hospitals(m, data, highlight=hid)
        if state.emergency_point:
            point(m, state.emergency_point, ORIGIN_COLOR, "Ubicación")
        folium.LayerControl(collapsed=True).add_to(m)
        ret = st_folium(m, key="emergency_map", height=620, use_container_width=True,
                        returned_objects=["last_clicked"])
        click = handle_click(ret, "emergency")
        if click:
            state.emergency_point = click
            state._clear_place_emergency = True
            st.rerun()

    with right:
        st.selectbox("Ubicación", list(data.place_coords), key="place_emergency", index=None,
                     placeholder="Lugar o clic en el mapa", on_change=set_emergency_place)
        if error:
            st.warning(error)
        if not info:
            st.markdown(f"<p class='note'>{len(data.hospitals)} hospitales y centros de salud. "
                        "Cada color es el área que atiende uno de ellos.</p>", unsafe_allow_html=True)
            return
        h = info["hospital"]
        tipo = "Hospital" if h["tipo"] == "hospital" else "Unidad pública de salud"
        label("Hospital asignado")
        st.markdown(f"<div class='hosp'><div class='name'>{html.escape(h['name'])}</div>"
                    f"<div class='sub'>{tipo}</div></div>", unsafe_allow_html=True)
        stats([
            ("Distancia", fmt_km(info["distance_m"])),
            ("Tiempo estimado", fmt_eta(info["eta_s"])),
            ("Búsqueda de la región", fmt_ms(info["lookup_s"])),
            ("Cálculo de la ruta", fmt_ms(info["result"].elapsed)),
        ])
        if not info["inside_map"]:
            st.caption("El punto está justo fuera del mapa; se usó el hospital más cercano en línea recta.")
        if info["fallback"]:
            st.caption("No había ruta al hospital de la región; se usó el siguiente más cercano.")

        label("Comparación por calle")
        best = data.service.nearest_by_network(*state.emergency_point)
        if best["hospital_id"] == h["hospital_id"]:
            st.markdown("<p class='note'>También es el hospital más cercano siguiendo las calles.</p>",
                        unsafe_allow_html=True)
        else:
            other = data.hospitals.set_index("hospital_id").loc[best["hospital_id"], "name"]
            st.markdown(f"<p class='note'>Siguiendo las calles, <b>{html.escape(other)}</b> queda más cerca: "
                        f"{fmt_km(best['cost'])} contra {fmt_km(info['distance_m'])}. Las regiones se "
                        "trazan en línea recta y los sentidos de las calles pueden alargar el camino.</p>",
                        unsafe_allow_html=True)
        with st.expander("Lista de hospitales"):
            st.dataframe(
                data.hospitals[["name", "tipo", "node_dist_m"]].rename(columns={
                    "name": "Nombre", "tipo": "Tipo", "node_dist_m": "Distancia a la calle (m)"}),
                hide_index=True, use_container_width=True)


# --- Resultados ---------------------------------------------------------------------------

def results_mode() -> None:
    page_header("Resultados", "Gráficas y tablas de las pruebas de cada parte del sistema.")
    r = config.RESULTS_DIR
    t1, t2, t3 = st.tabs(["Vértice más cercano", "Algoritmos de búsqueda", "Emergencias"])
    with t1:
        st.image(str(r / "componente1" / "comparacion.png"),
                 caption="Tiempo de búsqueda del vértice más cercano, en escala logarítmica.")
        df = pd.read_csv(r / "componente1" / "tiempos.csv")
        st.dataframe(df[["nombre", "distancia_m", "kdtree_us", "brute_us", "speedup_brute_vs_kd"]].rename(columns={
            "nombre": "Lugar", "distancia_m": "Distancia al vértice (m)", "kdtree_us": "Árbol KD (µs)",
            "brute_us": "Búsqueda exhaustiva (µs)", "speedup_brute_vs_kd": "Veces más rápido"}),
            hide_index=True, use_container_width=True,
            column_config={c: st.column_config.NumberColumn(format="%.1f") for c in
                           ["Distancia al vértice (m)", "Árbol KD (µs)", "Búsqueda exhaustiva (µs)",
                            "Veces más rápido"]})
    with t2:
        c1, c2 = st.columns(2)
        c1.image(str(r / "componente2" / "tiempos.png"), caption="Tiempo promedio por categoría de distancia.")
        c2.image(str(r / "componente2" / "nodos_expandidos.png"), caption="Nodos explorados.")
        c1.image(str(r / "componente2" / "costo_vs_optimo.png"), caption="Longitud de la ruta respecto a la más corta.")
        c2.image(str(r / "componente2" / "mapa_rutas.png"), caption="Rutas de cada algoritmo en la pareja más lejana.")
    with t3:
        c1, c2 = st.columns(2)
        c1.image(str(r / "componente3" / "voronoi.png"), caption="Región que atiende cada hospital.")
        c2.image(str(r / "componente3" / "rutas_ejemplo.png"), caption="Rutas de ejemplo.")
        ev = pd.read_csv(r / "componente3" / "voronoi_vs_calle.csv")
        st.markdown(f"<p class='note'>En {len(ev)} puntos al azar, el hospital de la región fue también el "
                    f"más cercano por calle en el <b>{ev['coincide'].mean() * 100:.0f}%</b> de los casos.</p>",
                    unsafe_allow_html=True)
        ex = pd.read_csv(r / "componente3" / "ejemplos.csv")
        ex["distancia_ruta_m"] /= 1000
        st.dataframe(ex[["lugar", "hospital", "distancia_ruta_m", "eta_min", "coincide"]].rename(columns={
            "lugar": "Lugar", "hospital": "Hospital asignado", "distancia_ruta_m": "Distancia (km)",
            "eta_min": "Tiempo estimado (min)", "coincide": "Más cercano por calle"}),
            hide_index=True, use_container_width=True,
            column_config={"Distancia (km)": st.column_config.NumberColumn(format="%.2f"),
                           "Tiempo estimado (min)": st.column_config.NumberColumn(format="%.1f")})


if section == SECTIONS[0]:
    planner_mode()
elif section == SECTIONS[1]:
    emergency_mode()
else:
    results_mode()

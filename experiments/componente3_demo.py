"""Componente 3: hospitales, partición de Voronoi y servicio de emergencias.

Uso:
    python -m experiments.componente3_demo              # usa data/hospitales.geojson (o lo descarga)
    python -m experiments.componente3_demo --descargar  # vuelve a descargar los hospitales de OSM

Genera:
- data/hospitales.geojson y data/voronoi.geojson.
- results/componente3/hospitales.csv: hospitales con su nodo más cercano.
- results/componente3/voronoi.png y voronoi.html: partición de Voronoi sobre el mapa.
- results/componente3/ejemplos.csv: las 20 ubicaciones del Componente 1 -> hospital, ruta, ETA.
- results/componente3/rutas_ejemplo.png y rutas_ejemplo.html: rutas de algunas ubicaciones.
- results/componente3/voronoi_vs_calle.csv: evaluación del Voronoi contra el hospital
  más cercano por calle en 500 nodos al azar.
- results/componente3/resumen.md: tablas para el reporte.
"""

import random
import statistics
import sys
import time

import folium
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import osmnx as ox  # noqa: E402
import pandas as pd  # noqa: E402

from src import config  # noqa: E402
from src.emergency import EmergencyService, load_hospitals, load_voronoi  # noqa: E402
from src.graph_loader import load_graph  # noqa: E402
from src.nearest import NearestNodeFinder  # noqa: E402
from src.planner import RoutePlanner  # noqa: E402

SEED = 42
SAMPLE_NODES = 500
# Ubicaciones del Componente 1 que se dibujan en el mapa de ejemplo.
MAP_EXAMPLES = ["Tec de Monterrey campus Guadalajara", "Plaza Galerías Guadalajara",
                "Basílica de Zapopan", "Rancho Contento", "Parque Metropolitano de Guadalajara",
                "CUCBA (UdeG Las Agujas)"]
PALETTE = plt.get_cmap("tab20").colors


def color(i: int) -> str:
    r, g, b = PALETTE[i % len(PALETTE)]
    return f"#{int(r * 255):02x}{int(g * 255):02x}{int(b * 255):02x}"


def fmt_min(seconds: float) -> str:
    return f"{seconds / 60:.1f}"


def main() -> None:
    out = config.RESULTS_C3_DIR
    out.mkdir(parents=True, exist_ok=True)

    G, G_proj = load_graph(), load_graph(projected=True)
    finder = NearestNodeFinder(G_proj)
    planner = RoutePlanner(G, finder)
    refresh = "--descargar" in sys.argv

    t0 = time.perf_counter()
    hospitals = load_hospitals(G, finder, refresh=refresh)
    t_hosp = time.perf_counter() - t0
    t0 = time.perf_counter()
    voronoi = load_voronoi(hospitals, finder, refresh=True)
    t_vor = time.perf_counter() - t0
    service = EmergencyService(G, finder, planner, hospitals, voronoi)
    print(f"{len(hospitals)} hospitales ({t_hosp:.2f} s); Voronoi construido en {t_vor * 1e3:.1f} ms")

    hosp_table = hospitals.drop(columns="geometry").merge(
        voronoi[["hospital_id", "area_km2"]], on="hospital_id")
    hosp_table.to_csv(out / "hospitales.csv", index=False, float_format="%.6f")

    examples = run_examples(service)
    examples.to_csv(out / "ejemplos.csv", index=False, float_format="%.4f")

    evaluation = evaluate_voronoi(service, G)
    evaluation.to_csv(out / "voronoi_vs_calle.csv", index=False, float_format="%.2f")

    plot_voronoi(out, G_proj, hospitals, voronoi)
    folium_voronoi(out, hospitals, voronoi)
    routes = {name: service.nearest_hospital_route(r.lat, r.lon)
              for name, r in examples.set_index("lugar").iterrows() if name in MAP_EXAMPLES}
    plot_routes(out, G, hospitals, voronoi, routes, examples)
    folium_routes(out, hospitals, voronoi, routes, examples)
    write_summary(out, hosp_table, examples, evaluation, t_vor)
    print(f"\nResultados en {out}")


def run_examples(service: EmergencyService) -> pd.DataFrame:
    """Las 20 coordenadas del Componente 1 como ubicaciones de emergencia."""
    places = pd.read_csv(config.COORDS_C1_PATH)
    rows = []
    for p in places.itertuples():
        r = service.nearest_hospital_route(p.lat, p.lon)
        best = service.nearest_by_network(p.lat, p.lon)
        h = r["hospital"]
        rows.append({
            "lugar": p.nombre, "lat": p.lat, "lon": p.lon,
            "hospital": h["name"], "hospital_id": h["hospital_id"],
            "distancia_ruta_m": r["distance_m"], "eta_min": r["eta_s"] / 60,
            "nodos_ruta": r["result"].num_nodes, "nodos_expandidos": r["result"].nodes_expanded,
            "tiempo_celda_ms": r["lookup_s"] * 1e3, "tiempo_astar_ms": r["result"].elapsed * 1e3,
            "hospital_por_calle": service.hospitals.loc[best["hospital_id"], "name"],
            "distancia_por_calle_m": best["cost"],
            "coincide": best["hospital_id"] == h["hospital_id"],
        })
        print(f"{p.nombre:38s} -> {h['name'][:40]:40s} {r['distance_m']:8,.0f} m "
              f"{r['eta_s'] / 60:5.1f} min  {'' if rows[-1]['coincide'] else '(por calle: otro)'}")
    return pd.DataFrame(rows)


def evaluate_voronoi(service: EmergencyService, G) -> pd.DataFrame:
    """Compara el hospital de la celda contra el más cercano por calle en nodos al azar."""
    rng = random.Random(SEED)
    nodes = rng.sample(sorted(G.nodes), SAMPLE_NODES)
    rows = []
    for n in nodes:
        lat, lon = G.nodes[n]["y"], G.nodes[n]["x"]
        cell = service.locate(lat, lon)["hospital_id"]
        best = service.nearest_by_network(lat, lon)
        if best["hospital_id"] == cell:
            cell_cost = best["cost"]
        else:
            cell_node = int(service.hospitals.loc[cell, "node_id"])
            cell_cost = service.planner.route(n, cell_node).cost
        rows.append({"nodo": n, "hospital_voronoi": cell, "hospital_por_calle": best["hospital_id"],
                     "dist_voronoi_m": cell_cost, "dist_por_calle_m": best["cost"],
                     "coincide": cell == best["hospital_id"]})
    df = pd.DataFrame(rows)
    df["extra_m"] = df["dist_voronoi_m"] - df["dist_por_calle_m"]
    return df


# --- Gráficas y mapas -------------------------------------------------------------------

def plot_voronoi(out, G_proj, hospitals, voronoi) -> None:
    fig, ax = ox.plot_graph(G_proj, node_size=0, edge_color="#bbbbbb", edge_linewidth=0.3,
                            bgcolor="white", show=False, close=False, figsize=(11, 11))
    for i, cell in voronoi.iterrows():
        voronoi.loc[[i]].plot(ax=ax, color=color(int(cell.hospital_id)), alpha=0.35,
                              edgecolor="black", linewidth=1)
    ax.scatter(hospitals["x"], hospitals["y"], c="red", s=60, marker="P", edgecolor="white",
               linewidth=0.8, zorder=5)
    for h in hospitals.itertuples():
        ax.annotate(str(h.hospital_id), (h.x, h.y), xytext=(4, 4), textcoords="offset points",
                    fontsize=8, weight="bold", zorder=6)
    ax.set_title("Partición de Voronoi: área de influencia de cada hospital", fontsize=13)
    fig.savefig(out / "voronoi.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def _folium_base(hospitals, voronoi) -> folium.Map:
    m = folium.Map(location=config.CENTER_POINT, zoom_start=12)
    cells = voronoi.to_crs("EPSG:4326")
    layer = folium.FeatureGroup(name="Voronoi")
    for cell in cells.itertuples():
        folium.GeoJson(
            cell.geometry.__geo_interface__,
            style_function=lambda _, c=color(cell.hospital_id): {
                "fillColor": c, "color": "#333", "weight": 1, "fillOpacity": 0.3},
            tooltip=f"{cell.name} ({cell.area_km2} km²)",
        ).add_to(layer)
    layer.add_to(m)
    for h in hospitals.itertuples():
        folium.Marker((h.lat, h.lon), tooltip=f"{h.hospital_id}. {h.name}",
                      icon=folium.Icon(color="red", icon="plus")).add_to(m)
    return m


def folium_voronoi(out, hospitals, voronoi) -> None:
    m = _folium_base(hospitals, voronoi)
    folium.LayerControl().add_to(m)
    m.save(out / "voronoi.html")


def plot_routes(out, G, hospitals, voronoi, routes, examples) -> None:
    fig, ax = ox.plot_graph(G, node_size=0, edge_color="#cccccc", edge_linewidth=0.3,
                            bgcolor="white", show=False, close=False, figsize=(11, 11))
    voronoi.to_crs("EPSG:4326").boundary.plot(ax=ax, color="#555", linewidth=0.8, linestyle="--")
    ax.scatter(hospitals["lon"], hospitals["lat"], c="red", s=50, marker="P", zorder=5)
    for i, (name, r) in enumerate(routes.items()):
        lats, lons = zip(*r["coords"])
        c = color(i * 2)
        ax.plot(lons, lats, color=c, linewidth=2.5, zorder=4,
                label=f"{name} → {r['hospital']['name']} ({r['distance_m'] / 1000:.1f} km)")
        p = examples.set_index("lugar").loc[name]
        ax.scatter([p.lon], [p.lat], color=c, s=60, edgecolor="black", zorder=6)
    ax.legend(loc="lower left", fontsize=7, framealpha=0.9)
    ax.set_title("Servicio de emergencias: ruta (A*) al hospital de la celda", fontsize=13)
    fig.savefig(out / "rutas_ejemplo.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def folium_routes(out, hospitals, voronoi, routes, examples) -> None:
    m = _folium_base(hospitals, voronoi)
    for i, (name, r) in enumerate(routes.items()):
        layer = folium.FeatureGroup(name=name)
        c = color(i * 2)
        folium.PolyLine(r["coords"], color=c, weight=5, opacity=0.9,
                        tooltip=f"{r['distance_m'] / 1000:.1f} km, {r['eta_s'] / 60:.1f} min").add_to(layer)
        p = examples.set_index("lugar").loc[name]
        folium.CircleMarker((p.lat, p.lon), radius=7, color="black", fill=True, fill_color=c,
                            fill_opacity=1, tooltip=f"{name} → {r['hospital']['name']}").add_to(layer)
        layer.add_to(m)
    folium.LayerControl(collapsed=False).add_to(m)
    m.save(out / "rutas_ejemplo.html")


# --- Resumen -------------------------------------------------------------------------------

def write_summary(out, hosp_table, examples, evaluation, t_vor) -> None:
    n_eval = len(evaluation)
    agree = evaluation["coincide"].mean() * 100
    wrong = evaluation[~evaluation["coincide"]]
    lines = [
        "# Componente 3 — Resultados",
        "",
        f"- {len(hosp_table)} hospitales y centros de salud (OpenStreetMap, ver decisión #10).",
        f"- Construcción de la partición de Voronoi: {t_vor * 1e3:.1f} ms.",
        f"- Búsqueda de la celda (índice espacial): {examples['tiempo_celda_ms'].mean():.3f} ms en promedio.",
        f"- Ruta con A*: {examples['tiempo_astar_ms'].mean():.2f} ms en promedio "
        f"(máximo {examples['tiempo_astar_ms'].max():.2f} ms).",
        "",
        "## Hospitales",
        "",
        "| # | Nombre | Tipo | Distancia al nodo (m) | Área de la celda (km²) |",
        "|---|---|---|---|---|",
    ]
    for h in hosp_table.itertuples():
        lines.append(f"| {h.hospital_id} | {h.name} | {h.tipo} | {h.node_dist_m:.1f} | {h.area_km2:.2f} |")
    lines += [
        "",
        "## Ejemplos (las 20 ubicaciones del Componente 1)",
        "",
        "| Lugar | Hospital asignado (Voronoi) | Ruta (km) | Tiempo estimado (min) | A* (ms) | ¿Es el más cercano por calle? |",
        "|---|---|---|---|---|---|",
    ]
    for e in examples.itertuples():
        check = "Sí" if e.coincide else f"No: {e.hospital_por_calle} ({e.distancia_por_calle_m / 1000:.1f} km)"
        lines.append(f"| {e.lugar} | {e.hospital} | {e.distancia_ruta_m / 1000:.2f} | "
                     f"{e.eta_min:.1f} | {e.tiempo_astar_ms:.2f} | {check} |")
    lines += [
        "",
        f"## Voronoi contra el hospital más cercano por calle ({n_eval} nodos al azar)",
        "",
        f"- El hospital de la celda es también el más cercano por calle en el **{agree:.1f}%** de los casos.",
        f"- En los {len(wrong)} casos restantes, la ruta al hospital de la celda es en promedio "
        f"**{wrong['extra_m'].mean():,.0f} m** más larga (mediana {wrong['extra_m'].median():,.0f} m, "
        f"máximo {wrong['extra_m'].max():,.0f} m)." if len(wrong) else "- No hubo diferencias.",
        f"- Diferencia relativa promedio en esos casos: "
        f"{(wrong['extra_m'] / wrong['dist_por_calle_m']).mean() * 100:.1f}%." if len(wrong) else "",
        f"- Distancia promedio por calle al hospital asignado: "
        f"{statistics.mean(evaluation['dist_voronoi_m']) / 1000:.2f} km.",
    ]
    (out / "resumen.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

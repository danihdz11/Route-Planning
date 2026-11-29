"""Componente 1: árbol KD vs. búsqueda exhaustiva para encontrar el nodo más cercano.

Uso: python -m experiments.componente1_benchmark

Genera en results/componente1/:
- tiempos.csv: tiempo por coordenada y método.
- resumen.md: estadísticas del grafo, tiempo de construcción y tabla comparativa.
- comparacion.png: gráfica de barras de tiempos de búsqueda.
- mapa_coordenadas.png y mapa_coordenadas.html: las 20 coordenadas y su nodo más cercano.
"""

import platform
import statistics
import time

import folium
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import osmnx as ox  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.spatial import KDTree as ScipyKDTree  # noqa: E402

from src import config  # noqa: E402
from src.coordinates import latlon_to_xy  # noqa: E402
from src.graph_loader import graph_summary, load_graph  # noqa: E402
from src.kdtree import KDTree  # noqa: E402
from src.nearest import NearestNodeFinder  # noqa: E402

BUILD_REPEATS = 5
ROUNDS = 5
REPEATS = {"kdtree": 500, "brute": 10, "brute_numpy": 200, "scipy": 500}


def avg_time(fn, repeats: int, rounds: int = ROUNDS):
    """Tiempo por llamada (s) de fn() y su último resultado.

    Se hacen `rounds` rondas de `repeats` llamadas y se toma la ronda más rápida,
    como recomienda `timeit`: las rondas lentas reflejan ruido del sistema, no del algoritmo.
    """
    best = float("inf")
    for _ in range(rounds):
        start = time.perf_counter()
        for _ in range(repeats):
            result = fn()
        best = min(best, (time.perf_counter() - start) / repeats)
    return best, result


def main() -> None:
    out = config.RESULTS_C1_DIR
    out.mkdir(parents=True, exist_ok=True)

    G = load_graph(projected=False)
    G_proj = load_graph(projected=True)
    finder = NearestNodeFinder(G_proj)
    crs = finder.crs

    build_times = [finder.build_time]
    for _ in range(BUILD_REPEATS - 1):
        start = time.perf_counter()
        KDTree(finder.points, finder.node_ids)
        build_times.append(time.perf_counter() - start)

    start = time.perf_counter()
    scipy_tree = ScipyKDTree(finder.points)
    scipy_build = time.perf_counter() - start

    coords = pd.read_csv(config.COORDS_C1_PATH)
    lats, lons = coords["lat"].to_numpy(), coords["lon"].to_numpy()
    xs, ys = latlon_to_xy(lats, lons, crs)
    osmnx_nodes = ox.distance.nearest_nodes(G_proj, xs, ys)

    rows = []
    for i, row in coords.iterrows():
        x, y = xs[i], ys[i]
        t_kd, (n_kd, d_kd) = avg_time(lambda: finder.find_xy(x, y, "kdtree"), REPEATS["kdtree"])
        visited = finder.tree.last_visited
        t_bf, (n_bf, _) = avg_time(lambda: finder.find_xy(x, y, "brute"), REPEATS["brute"])
        t_np, (n_np, _) = avg_time(lambda: finder.find_xy(x, y, "brute_numpy"), REPEATS["brute_numpy"])
        t_sp, (_, j_sp) = avg_time(lambda: scipy_tree.query((x, y)), REPEATS["scipy"])
        n_sp = finder.node_ids[j_sp]
        rows.append({
            "nombre": row["nombre"],
            "lat": row["lat"],
            "lon": row["lon"],
            "x": x,
            "y": y,
            "nodo": n_kd,
            "distancia_m": round(d_kd, 2),
            "nodos_visitados_kd": visited,
            "kdtree_us": t_kd * 1e6,
            "brute_us": t_bf * 1e6,
            "brute_numpy_us": t_np * 1e6,
            "scipy_us": t_sp * 1e6,
            "speedup_brute_vs_kd": t_bf / t_kd,
            "coinciden": n_kd == n_bf == n_np == n_sp == int(osmnx_nodes[i]),
        })

    df = pd.DataFrame(rows)
    df.to_csv(out / "tiempos.csv", index=False, float_format="%.4f")

    summary = graph_summary(G_proj)
    write_summary(out, df, summary, build_times, scipy_build, finder)
    plot_times(out, df)
    plot_map(out, G_proj, df)
    folium_map(out, G, df)

    print(f"Nodos: {summary['nodos']:,}  Aristas: {summary['aristas']:,}  CRS: {summary['crs']}")
    print(f"Construcción árbol KD: {statistics.mean(build_times):.3f} s (promedio de {BUILD_REPEATS})")
    print(df[["nombre", "nodo", "distancia_m", "kdtree_us", "brute_us", "speedup_brute_vs_kd", "coinciden"]]
          .to_string(index=False, float_format=lambda v: f"{v:,.2f}"))
    print(f"\nResultados en {out}")


def write_summary(out, df, summary, build_times, scipy_build, finder) -> None:
    mean = df[["kdtree_us", "brute_us", "brute_numpy_us", "scipy_us"]].mean()
    lines = [
        "# Componente 1 — Resultados",
        "",
        f"- Zona: {config.CENTER_NAME}, radio {config.GRAPH_DIST} m, red `{config.NETWORK_TYPE}`",
        f"- Nodos: {summary['nodos']:,} | Aristas: {summary['aristas']:,} | CRS proyectado: `{summary['crs']}`",
        f"- Altura del árbol KD: {finder.tree.depth()} (mínima teórica: {finder.tree.size.bit_length()})",
        f"- Equipo: {platform.processor() or platform.machine()} | {platform.system()} | "
        f"Python {platform.python_version()}",
        "",
        "## Tiempo de construcción",
        "",
        "| Árbol | Tiempo |",
        "|---|---|",
        f"| KD propio (promedio de {len(build_times)}) | {statistics.mean(build_times) * 1e3:,.1f} ms |",
        f"| KD propio (mínimo) | {min(build_times) * 1e3:,.1f} ms |",
        f"| `scipy.spatial.KDTree` (referencia) | {scipy_build * 1e3:,.1f} ms |",
        "",
        f"## Tiempo promedio de búsqueda (20 coordenadas, mejor de {ROUNDS} rondas por coordenada)",
        "",
        "| Método | Promedio por búsqueda | Complejidad |",
        "|---|---|---|",
        f"| Árbol KD propio | {mean['kdtree_us']:,.2f} µs | O(log n) promedio |",
        f"| Exhaustiva (Python puro) | {mean['brute_us']:,.2f} µs | O(n) |",
        f"| Exhaustiva vectorizada (NumPy) | {mean['brute_numpy_us']:,.2f} µs | O(n) |",
        f"| `scipy.spatial.KDTree` (referencia) | {mean['scipy_us']:,.2f} µs | O(log n) promedio |",
        "",
        f"- El árbol KD es **{mean['brute_us'] / mean['kdtree_us']:,.0f}x** más rápido que la búsqueda exhaustiva en Python puro.",
        f"- En promedio el árbol KD revisa **{df['nodos_visitados_kd'].mean():.0f}** nodos de {summary['nodos']:,}.",
        f"- Los 4 métodos y `ox.distance.nearest_nodes` coinciden en {int(df['coinciden'].sum())}/{len(df)} coordenadas.",
        "",
        "## Detalle por coordenada",
        "",
        "| # | Lugar | Nodo | Dist. (m) | KD (µs) | Exhaustiva (µs) | NumPy (µs) | Speedup |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for i, r in df.iterrows():
        lines.append(
            f"| {i + 1} | {r['nombre']} | {r['nodo']} | {r['distancia_m']:.1f} | {r['kdtree_us']:.2f} | "
            f"{r['brute_us']:,.0f} | {r['brute_numpy_us']:,.0f} | {r['speedup_brute_vs_kd']:,.0f}x |"
        )
    (out / "resumen.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def plot_times(out, df) -> None:
    fig, ax = plt.subplots(figsize=(13, 6))
    idx = range(len(df))
    w = 0.27
    ax.bar([i - w for i in idx], df["kdtree_us"], w, label="Árbol KD")
    ax.bar(list(idx), df["brute_numpy_us"], w, label="Exhaustiva (NumPy)")
    ax.bar([i + w for i in idx], df["brute_us"], w, label="Exhaustiva (Python)")
    ax.set_yscale("log")
    ax.set_ylim(top=df["brute_us"].max() * 15)
    ax.set_ylabel("Tiempo por búsqueda (µs, escala log)")
    ax.set_title("Búsqueda del nodo más cercano: árbol KD vs. búsqueda exhaustiva")
    ax.set_xticks(list(idx))
    ax.set_xticklabels(df["nombre"], rotation=60, ha="right", fontsize=8)
    ax.legend(loc="upper center", ncol=3)
    ax.grid(axis="y", which="both", alpha=0.3)
    fig.tight_layout()
    fig.savefig(out / "comparacion.png", dpi=150)
    plt.close(fig)


def plot_map(out, G_proj, df) -> None:
    fig, ax = ox.plot_graph(G_proj, node_size=0, edge_color="#999999", edge_linewidth=0.3,
                            bgcolor="white", show=False, close=False, figsize=(10, 10))
    nodes_x = [G_proj.nodes[n]["x"] for n in df["nodo"]]
    nodes_y = [G_proj.nodes[n]["y"] for n in df["nodo"]]
    ax.scatter(df["x"], df["y"], c="red", s=25, zorder=3, label="Coordenada consultada")
    ax.scatter(nodes_x, nodes_y, c="blue", s=12, zorder=4, label="Nodo más cercano")
    for i, r in df.iterrows():
        ax.annotate(str(i + 1), (r["x"], r["y"]), fontsize=8, xytext=(4, 4), textcoords="offset points")
    ax.legend(loc="lower left")
    ax.set_title("20 coordenadas y su nodo más cercano")
    fig.savefig(out / "mapa_coordenadas.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def folium_map(out, G, df) -> None:
    m = folium.Map(location=config.CENTER_POINT, zoom_start=13)
    for i, r in df.iterrows():
        node = G.nodes[r["nodo"]]
        folium.Marker(
            (r["lat"], r["lon"]),
            tooltip=f"{i + 1}. {r['nombre']}",
            popup=f"Nodo {r['nodo']}<br>{r['distancia_m']:.1f} m",
        ).add_to(m)
        folium.CircleMarker((node["y"], node["x"]), radius=4, color="blue", fill=True).add_to(m)
        folium.PolyLine([(r["lat"], r["lon"]), (node["y"], node["x"])], color="blue", weight=2).add_to(m)
    m.save(str(out / "mapa_coordenadas.html"))


if __name__ == "__main__":
    main()

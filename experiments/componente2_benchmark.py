"""Componente 2: comparación de los 7 algoritmos de búsqueda sobre 15 parejas de nodos.

Uso:
    python -m experiments.componente2_benchmark            # usa data/parejas_componente2.csv (o lo crea)
    python -m experiments.componente2_benchmark --nuevas   # vuelve a seleccionar las parejas

Genera:
- data/parejas_componente2.csv: 5 parejas por categoría (≤1000 m, 1000–5000 m, >5000 m).
- results/componente2/resultados.csv: las 105 corridas (15 parejas × 7 algoritmos).
- results/componente2/resumen.md: tablas de promedios y detalle por pareja.
- results/componente2/tiempos.png, costo_vs_optimo.png, nodos_expandidos.png.
- results/componente2/mapa_rutas.png y mapa_rutas.html: rutas de todos los algoritmos en la pareja más larga.
"""

import platform
import random
import subprocess
import sys

import folium
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import osmnx as ox  # noqa: E402
import pandas as pd  # noqa: E402

from src import config  # noqa: E402
from src.graph_loader import load_graph  # noqa: E402
from src.planner import path_coords  # noqa: E402
from src.search import ALGORITHM_NAMES, ALGORITHMS  # noqa: E402
from src.utils.distances import node_haversine  # noqa: E402

SEED = 42
PAIRS_PER_CATEGORY = 5
TIMEOUT_S = 60.0
# Las búsquedas rápidas (ms) se repiten y se toma la más rápida, para quitar ruido del sistema.
REPEATS = 5
REPEAT_IF_FASTER_THAN_S = 1.0

CATEGORIES = [  # (nombre, mínimo exclusivo, máximo inclusivo) en metros, línea recta
    ("corta (≤1 km)", 0, 1000),
    ("media (1–5 km)", 1000, 5000),
    ("larga (>5 km)", 5000, float("inf")),
]
CATEGORY_ORDER = [c[0] for c in CATEGORIES]
COLORS = {
    "bfs": "#1f77b4", "dfs": "#7f7f7f", "ucs": "#2ca02c", "iddfs": "#9467bd",
    "bidirectional": "#ff7f0e", "greedy": "#d62728", "astar": "#17becf",
}


def select_pairs(G) -> pd.DataFrame:
    """Elige al azar (semilla fija) parejas de nodos hasta llenar 5 por categoría.

    La distancia es la línea recta (haversine) entre los dos nodos. Como el grafo es la
    componente fuertemente conexa más grande, siempre existe ruta; aun así se verifica
    en el benchmark (todos los algoritmos completos la encuentran).
    """
    rng = random.Random(SEED)
    nodes = sorted(G.nodes)
    buckets = {name: [] for name in CATEGORY_ORDER}
    used = set()
    while any(len(b) < PAIRS_PER_CATEGORY for b in buckets.values()):
        s, t = rng.sample(nodes, 2)
        if s in used or t in used:
            continue
        d = node_haversine(G, s, t)
        for name, lo, hi in CATEGORIES:
            if lo < d <= hi and len(buckets[name]) < PAIRS_PER_CATEGORY:
                buckets[name].append((s, t, d))
                used.update((s, t))
                break

    rows = []
    for name in CATEGORY_ORDER:
        for s, t, d in buckets[name]:
            rows.append({
                "pareja": len(rows) + 1,
                "categoria": name,
                "origen": s,
                "destino": t,
                "distancia_recta_m": round(d, 1),
                "origen_lat": G.nodes[s]["y"], "origen_lon": G.nodes[s]["x"],
                "destino_lat": G.nodes[t]["y"], "destino_lon": G.nodes[t]["x"],
            })
    return pd.DataFrame(rows)


def run_once(fn, G, s, t):
    best = fn(G, s, t, timeout=TIMEOUT_S)
    if best.elapsed < REPEAT_IF_FASTER_THAN_S:
        for _ in range(REPEATS - 1):
            r = fn(G, s, t, timeout=TIMEOUT_S)
            if r.elapsed < best.elapsed:
                best = r
    return best


def machine() -> str:
    cpu = platform.processor() or platform.machine()
    if sys.platform == "darwin":
        try:
            cpu = subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip()
        except (OSError, subprocess.CalledProcessError):
            pass
    return f"{cpu} | {platform.system()} {platform.release()} | Python {platform.python_version()}"


def main() -> None:
    out = config.RESULTS_DIR / "componente2"
    out.mkdir(parents=True, exist_ok=True)
    pairs_path = config.DATA_DIR / "parejas_componente2.csv"

    G = load_graph()
    if "--nuevas" in sys.argv or not pairs_path.exists():
        pairs = select_pairs(G)
        pairs.to_csv(pairs_path, index=False)
        print(f"Parejas guardadas en {pairs_path}")
    else:
        pairs = pd.read_csv(pairs_path)

    rows, routes = [], {}
    for p in pairs.itertuples():
        for name, fn in ALGORITHMS.items():
            r = run_once(fn, G, int(p.origen), int(p.destino))
            routes[(p.pareja, name)] = r.path
            rows.append({
                "pareja": p.pareja,
                "categoria": p.categoria,
                "distancia_recta_m": p.distancia_recta_m,
                "algoritmo": name,
                "tiempo_ms": r.elapsed * 1e3,
                "costo_m": r.cost if r.found else np.nan,
                "nodos_ruta": len(r.path),
                "nodos_expandidos": r.nodes_expanded,
                "encontro": r.found,
                "excedio_limite": r.timed_out,
            })
            status = "TIEMPO LÍMITE" if r.timed_out else f"{r.cost:,.0f} m"
            print(f"Pareja {p.pareja:2d} {p.categoria:15s} {name:14s} {r.elapsed * 1e3:10.2f} ms  {status}")

    df = pd.DataFrame(rows)
    optimal = df[df["algoritmo"] == "ucs"].set_index("pareja")["costo_m"]
    df["costo_optimo_m"] = df["pareja"].map(optimal)
    df["costo_vs_optimo"] = df["costo_m"] / df["costo_optimo_m"]
    df.to_csv(out / "resultados.csv", index=False, float_format="%.4f")

    write_summary(out, df, pairs)
    plot_times(out, df)
    plot_cost_ratio(out, df)
    plot_expanded(out, df)
    longest = int(pairs.loc[pairs["distancia_recta_m"].idxmax(), "pareja"])
    plot_routes(out, G, pairs, routes, longest)
    folium_routes(out, G, pairs, routes, longest)
    print(f"\nResultados en {out}")


def _avg_table(df, column, fmt) -> list[str]:
    pivot = df.pivot_table(index="algoritmo", columns="categoria", values=column, aggfunc="mean")
    pivot = pivot.reindex(index=list(ALGORITHMS), columns=CATEGORY_ORDER)
    lines = ["| Algoritmo | " + " | ".join(CATEGORY_ORDER) + " |", "|---" * (len(CATEGORY_ORDER) + 1) + "|"]
    for alg, row in pivot.iterrows():
        lines.append(f"| {ALGORITHM_NAMES[alg]} | " + " | ".join(fmt(v) for v in row) + " |")
    return lines


def write_summary(out, df, pairs) -> None:
    n_timeouts = int(df["excedio_limite"].sum())
    lines = [
        "# Componente 2 — Resultados",
        "",
        f"- Grafo: {config.CENTER_NAME}, radio {config.GRAPH_DIST} m, red `{config.NETWORK_TYPE}`",
        "- Peso de las aristas: `length` (metros). Distancia para clasificar parejas: línea recta (haversine).",
        f"- Corridas: {len(df)} ({len(pairs)} parejas × {len(ALGORITHMS)} algoritmos). "
        f"Límite de tiempo: {TIMEOUT_S:.0f} s; corridas que lo excedieron: {n_timeouts}.",
        f"- Las corridas de menos de {REPEAT_IF_FASTER_THAN_S:.0f} s se repitieron {REPEATS} veces "
        "y se reporta la más rápida.",
        f"- Equipo: {machine()}",
        "",
        "## Parejas",
        "",
        "| # | Categoría | Origen | Destino | Línea recta (m) | Ruta óptima (m) |",
        "|---|---|---|---|---|---|",
    ]
    opt = df[df["algoritmo"] == "ucs"].set_index("pareja")["costo_m"]
    for p in pairs.itertuples():
        lines.append(f"| {p.pareja} | {p.categoria} | {p.origen} | {p.destino} | "
                     f"{p.distancia_recta_m:,.0f} | {opt[p.pareja]:,.0f} |")

    lines += ["", "## Tiempo promedio (ms) por categoría", ""]
    lines += _avg_table(df, "tiempo_ms", lambda v: f"{v:,.2f}")
    lines += ["", "## Nodos expandidos (promedio) por categoría", ""]
    lines += _avg_table(df, "nodos_expandidos", lambda v: f"{v:,.0f}")
    lines += ["", "## Costo de la ruta / costo óptimo (promedio; 1.00 = óptima)", ""]
    lines += _avg_table(df, "costo_vs_optimo", lambda v: f"{v:.2f}")

    lines += ["", "## Detalle de las 105 corridas", "",
              "| Pareja | Categoría | Algoritmo | Tiempo (ms) | Costo (m) | × óptimo | Nodos en ruta | Nodos expandidos |",
              "|---|---|---|---|---|---|---|---|"]
    for r in df.itertuples():
        cost = "no terminó" if r.excedio_limite else f"{r.costo_m:,.0f}"
        ratio = "—" if r.excedio_limite else f"{r.costo_vs_optimo:.2f}"
        lines.append(f"| {r.pareja} | {r.categoria} | {ALGORITHM_NAMES[r.algoritmo]} | {r.tiempo_ms:,.2f} | "
                     f"{cost} | {ratio} | {r.nodos_ruta:,} | {r.nodos_expandidos:,} |")
    (out / "resumen.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _grouped_bars(ax, df, column):
    pivot = df.pivot_table(index="categoria", columns="algoritmo", values=column, aggfunc="mean")
    pivot = pivot.reindex(index=CATEGORY_ORDER, columns=list(ALGORITHMS))
    n = len(ALGORITHMS)
    w = 0.8 / n
    x = np.arange(len(CATEGORY_ORDER))
    for i, alg in enumerate(ALGORITHMS):
        ax.bar(x + (i - (n - 1) / 2) * w, pivot[alg], w, label=ALGORITHM_NAMES[alg], color=COLORS[alg])
    ax.set_xticks(x)
    ax.set_xticklabels(CATEGORY_ORDER)
    ax.grid(axis="y", which="both", alpha=0.3)
    ax.legend(ncol=4, fontsize=9)


def plot_times(out, df) -> None:
    fig, ax = plt.subplots(figsize=(11, 6))
    _grouped_bars(ax, df, "tiempo_ms")
    ax.set_yscale("log")
    ax.set_ylabel("Tiempo promedio (ms, escala log)")
    ax.set_title("Tiempo de ejecución por algoritmo y distancia entre los nodos")
    fig.tight_layout()
    fig.savefig(out / "tiempos.png", dpi=150)
    plt.close(fig)


def plot_expanded(out, df) -> None:
    fig, ax = plt.subplots(figsize=(11, 6))
    _grouped_bars(ax, df, "nodos_expandidos")
    ax.set_yscale("log")
    ax.set_ylabel("Nodos expandidos (promedio, escala log)")
    ax.set_title("Nodos expandidos por algoritmo y distancia entre los nodos")
    fig.tight_layout()
    fig.savefig(out / "nodos_expandidos.png", dpi=150)
    plt.close(fig)


def plot_cost_ratio(out, df) -> None:
    fig, ax = plt.subplots(figsize=(11, 6))
    _grouped_bars(ax, df, "costo_vs_optimo")
    ax.set_yscale("log")
    ax.axhline(1, color="black", linewidth=1, linestyle="--")
    ax.set_ylabel("Longitud de la ruta / longitud óptima (escala log)")
    ax.set_title("Calidad de la ruta: 1 = ruta más corta posible")
    fig.tight_layout()
    fig.savefig(out / "costo_vs_optimo.png", dpi=150)
    plt.close(fig)


def plot_routes(out, G, pairs, routes, pareja) -> None:
    p = pairs.set_index("pareja").loc[pareja]
    # DFS se omite: su ruta da vueltas por casi todo el mapa y tapa a las demás.
    shown = [a for a in ALGORITHMS if a != "dfs" and routes[(pareja, a)]]
    fig, ax = ox.plot_graph(G, node_size=0, edge_color="#cccccc", edge_linewidth=0.3,
                            bgcolor="white", show=False, close=False, figsize=(11, 11))
    for i, alg in enumerate(shown):
        coords = path_coords(G, routes[(pareja, alg)])
        ax.plot([c[1] for c in coords], [c[0] for c in coords], color=COLORS[alg],
                linewidth=5 - i * 0.6, alpha=0.85, label=ALGORITHM_NAMES[alg])
    for node, label, c in [(p["origen"], "Origen", "green"), (p["destino"], "Destino", "red")]:
        ax.scatter(G.nodes[node]["x"], G.nodes[node]["y"], c=c, s=80, zorder=5, label=label)
    ax.legend(loc="lower left")
    ax.set_title(f"Pareja {pareja} ({p['distancia_recta_m']:,.0f} m en línea recta): rutas por algoritmo (sin DFS)")
    fig.savefig(out / "mapa_rutas.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def folium_routes(out, G, pairs, routes, pareja) -> None:
    p = pairs.set_index("pareja").loc[pareja]
    m = folium.Map(location=config.CENTER_POINT, zoom_start=13)
    for alg in ALGORITHMS:
        path = routes[(pareja, alg)]
        if not path:
            continue
        layer = folium.FeatureGroup(name=ALGORITHM_NAMES[alg], show=alg != "dfs")
        folium.PolyLine(path_coords(G, path),
                        color=COLORS[alg], weight=5, opacity=0.8, tooltip=ALGORITHM_NAMES[alg]).add_to(layer)
        layer.add_to(m)
    folium.Marker((p["origen_lat"], p["origen_lon"]), tooltip="Origen",
                  icon=folium.Icon(color="green")).add_to(m)
    folium.Marker((p["destino_lat"], p["destino_lon"]), tooltip="Destino",
                  icon=folium.Icon(color="red")).add_to(m)
    folium.LayerControl(collapsed=False).add_to(m)
    m.save(str(out / "mapa_rutas.html"))


if __name__ == "__main__":
    main()

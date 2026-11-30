import math
import random

import networkx as nx
import pytest

from src import config
from src.search import ALGORITHMS
from src.search.base import edge_cost, path_cost

OPTIMAL = ("ucs", "bidirectional", "astar")
FEWEST_EDGES = ("bfs", "iddfs")


def small_graph() -> nx.MultiDiGraph:
    """Grafo dirigido hecho a mano (coordenadas en metros, CRS proyectado).

        A --1--> B --1--> D          A -> C -> D es la ruta con menos aristas,
        |                 ^          A -> B -> E -> D la más corta (3 m).
        +-------10------> C --10-----+
                 B --1--> E --1--> D
    También hay una arista paralela A -> B de 5 m (debe tomarse la de 1 m)
    y una calle de un solo sentido D -> F sin regreso.
    """
    G = nx.MultiDiGraph(crs="EPSG:32613")
    pos = {"A": (0, 0), "B": (1, 0), "C": (1, -1), "D": (3, 0), "E": (2, 0), "F": (4, 0)}
    ids = {k: i for i, k in enumerate(pos)}
    for k, (x, y) in pos.items():
        G.add_node(ids[k], x=x, y=y)
    for u, v, w in [("A", "B", 1), ("A", "B", 5), ("A", "C", 10), ("C", "D", 10),
                    ("B", "E", 1), ("E", "D", 1), ("D", "F", 1)]:
        G.add_edge(ids[u], ids[v], length=w, travel_time=w)
    return G, ids


@pytest.mark.parametrize("name", ALGORITHMS)
def test_all_algorithms_find_valid_path(name):
    G, n = small_graph()
    r = ALGORITHMS[name](G, n["A"], n["D"])
    assert r.found and r.algorithm == name
    assert r.path[0] == n["A"] and r.path[-1] == n["D"]
    for u, v in zip(r.path, r.path[1:]):
        assert G.has_edge(u, v)  # respeta el sentido de las calles
    assert r.cost == pytest.approx(path_cost(G, r.path))
    assert r.nodes_expanded > 0 and r.elapsed >= 0


@pytest.mark.parametrize("name", OPTIMAL)
def test_optimal_algorithms(name):
    G, n = small_graph()
    r = ALGORITHMS[name](G, n["A"], n["D"])
    assert r.cost == pytest.approx(3)
    assert r.path == [n["A"], n["B"], n["E"], n["D"]]


@pytest.mark.parametrize("name", FEWEST_EDGES)
def test_bfs_iddfs_fewest_edges(name):
    G, n = small_graph()
    assert len(ALGORITHMS[name](G, n["A"], n["D"]).path) == 3


@pytest.mark.parametrize("name", ALGORITHMS)
def test_no_path_against_one_way(name):
    G, n = small_graph()
    r = ALGORITHMS[name](G, n["F"], n["A"])
    assert not r.found and r.path == [] and math.isinf(r.cost)


@pytest.mark.parametrize("name", ALGORITHMS)
def test_start_equals_goal(name):
    G, n = small_graph()
    r = ALGORITHMS[name](G, n["B"], n["B"])
    assert r.found and r.path == [n["B"]] and r.cost == 0


def test_parallel_edges_use_min_weight():
    G, n = small_graph()
    assert edge_cost(G, n["A"], n["B"]) == 1


def test_record_explored_order():
    G, n = small_graph()
    r = ALGORITHMS["astar"](G, n["A"], n["D"], record=True)
    assert r.explored_order[0] == n["A"] and r.explored_order[-1] == n["D"]


def test_timeout_is_reported():
    G = nx.MultiDiGraph(nx.path_graph(5000, create_using=nx.DiGraph))
    G.graph["crs"] = "EPSG:32613"
    for i in G.nodes:
        G.nodes[i].update(x=float(i), y=0.0)
    for u, v, d in G.edges(data=True):
        d["length"] = 1.0
    r = ALGORITHMS["iddfs"](G, 0, 4999, timeout=0.0)
    assert r.timed_out and not r.found


# --- Grafo real -------------------------------------------------------------

needs_graph = pytest.mark.skipif(not config.GRAPH_PATH.exists(), reason="Falta data/graph.graphml")


@needs_graph
def test_optimal_algorithms_match_networkx_on_real_graph():
    """networkx se usa SOLO aquí, como referencia para confirmar optimalidad."""
    from src.graph_loader import load_graph

    G = load_graph()
    rng = random.Random(7)
    nodes = list(G.nodes)
    for _ in range(5):
        s, t = rng.sample(nodes, 2)
        expected = nx.shortest_path_length(G, s, t, weight="length")
        for name in OPTIMAL:
            assert ALGORITHMS[name](G, s, t).cost == pytest.approx(expected), name
        assert ALGORITHMS["astar"](G, s, t, weight="travel_time").cost == pytest.approx(
            nx.shortest_path_length(G, s, t, weight="travel_time"))


@needs_graph
def test_bfs_and_iddfs_same_number_of_edges_on_real_graph():
    from src.graph_loader import load_graph

    G = load_graph()
    rng = random.Random(3)
    s, t = rng.sample(list(G.nodes), 2)
    expected = nx.shortest_path_length(G, s, t)  # número de aristas
    assert len(ALGORITHMS["bfs"](G, s, t).path) - 1 == expected
    # IDDFS puede tardar; un par cercano basta para validar
    near = next(v for v in nx.bfs_tree(G, s, depth_limit=15) if nx.shortest_path_length(G, s, v) == 15)
    assert len(ALGORITHMS["iddfs"](G, s, near).path) - 1 == 15


@needs_graph
def test_planner_accepts_ids_and_coordinates():
    from src.graph_loader import load_graph
    from src.nearest import NearestNodeFinder
    from src.planner import RoutePlanner

    G = load_graph()
    planner = RoutePlanner(G, NearestNodeFinder(load_graph(projected=True)))
    galerias, basilica = (20.676899, -103.432026), (20.721328, -103.392347)
    r = planner.route(galerias, basilica)
    assert r.found and r.algorithm == "astar"
    r2 = planner.route(r.path[0], r.path[-1], algorithm="ucs")
    assert r2.cost == pytest.approx(r.cost)
    assert len(planner.path_coords(r.path, detailed=False)) == len(r.path)
    coords = planner.path_coords(r.path)  # sigue la geometría de las calles: más puntos
    assert len(coords) >= len(r.path) and all(20 < lat < 21 for lat, _ in coords)
    G_node = G.nodes[r.path[-1]]
    assert coords[-1] == pytest.approx((G_node["y"], G_node["x"]))
    assert planner.travel_time(r.path) > 0

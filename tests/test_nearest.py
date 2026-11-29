import math
import random

import pandas as pd
import pytest

from src import config
from src.coordinates import latlon_to_xy, xy_to_latlon
from src.kdtree import KDTree
from src.utils.distances import euclidean, haversine


def brute_nearest(points, q):
    return min(range(len(points)), key=lambda i: euclidean(*points[i], *q))


def test_kdtree_matches_brute_force_on_random_points():
    rng = random.Random(42)
    points = [(rng.uniform(0, 10_000), rng.uniform(0, 10_000)) for _ in range(5_000)]
    ids = list(range(len(points)))
    tree = KDTree(points, ids)
    for _ in range(300):
        q = (rng.uniform(-500, 10_500), rng.uniform(-500, 10_500))
        node_id, dist = tree.nearest(q)
        expected = brute_nearest(points, q)
        assert math.isclose(dist, euclidean(*points[expected], *q))
        assert node_id == expected or math.isclose(dist, euclidean(*points[node_id], *q))


def test_kdtree_exact_point_and_single_point():
    tree = KDTree([(1.0, 2.0)], [99])
    assert tree.nearest((50.0, 50.0))[0] == 99
    tree = KDTree([(0, 0), (5, 5), (10, 0)], ["a", "b", "c"])
    assert tree.nearest((5, 5)) == ("b", 0.0)


def test_kdtree_is_balanced():
    n = 1_000
    tree = KDTree([(i, (i * 7919) % n) for i in range(n)], list(range(n)))
    assert tree.depth() == n.bit_length()


def test_coordinates_round_trip():
    lat, lon = config.CENTER_POINT
    x, y = latlon_to_xy(lat, lon, "EPSG:32613")
    lat2, lon2 = xy_to_latlon(x, y, "EPSG:32613")
    assert lat2 == pytest.approx(lat, abs=1e-9)
    assert lon2 == pytest.approx(lon, abs=1e-9)


def test_projected_distance_close_to_haversine():
    a, b = (20.676899, -103.432026), (20.721328, -103.392347)
    xa, ya = latlon_to_xy(*a, "EPSG:32613")
    xb, yb = latlon_to_xy(*b, "EPSG:32613")
    assert euclidean(xa, ya, xb, yb) == pytest.approx(haversine(*a, *b), rel=0.005)


@pytest.mark.skipif(not config.GRAPH_PROJ_PATH.exists(), reason="Falta data/graph_proj.graphml")
def test_finder_kdtree_equals_brute_on_20_coordinates():
    from src.graph_loader import load_graph
    from src.nearest import NearestNodeFinder

    G_proj = load_graph(projected=True)
    finder = NearestNodeFinder(G_proj)
    coords = pd.read_csv(config.COORDS_C1_PATH)
    assert len(coords) == 20
    for lat, lon in zip(coords["lat"], coords["lon"]):
        kd = finder.find(lat, lon, "kdtree")
        assert kd == finder.find(lat, lon, "brute")
        assert kd[0] == finder.find(lat, lon, "brute_numpy")[0]
        assert kd[0] in G_proj.nodes

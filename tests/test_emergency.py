import random

import geopandas as gpd
import pytest
import shapely

from src.coordinates import xy_to_latlon
from src.emergency import EmergencyService, build_voronoi, graph_boundary, load_hospitals, load_voronoi
from src.emergency.service import OutsideMapError
from src.graph_loader import load_graph
from src.nearest import NearestNodeFinder
from src.planner import RoutePlanner


@pytest.fixture(scope="module")
def setup():
    G, G_proj = load_graph(), load_graph(projected=True)
    finder = NearestNodeFinder(G_proj)
    hospitals = load_hospitals(G, finder)
    voronoi = load_voronoi(hospitals, finder)
    service = EmergencyService(G, finder, RoutePlanner(G, finder), hospitals, voronoi)
    return G, finder, hospitals, voronoi, service


def test_hospitals_have_nodes_in_graph(setup):
    G, _, hospitals, _, _ = setup
    assert len(hospitals) >= 8
    assert hospitals["name"].is_unique
    assert all(n in G for n in hospitals["node_id"])
    assert (hospitals["node_dist_m"] < 500).all()


def test_voronoi_cells_partition_the_map(setup):
    _, finder, hospitals, voronoi, _ = setup
    boundary = graph_boundary(finder)
    assert len(voronoi) == len(hospitals)
    # Las celdas cubren todo el mapa y no se traslapan.
    assert voronoi.area.sum() == pytest.approx(boundary.area, rel=1e-6)
    assert shapely.union_all(voronoi.geometry).symmetric_difference(boundary).area < 1.0
    # Cada hospital está dentro de su propia celda.
    cells = voronoi.set_index("hospital_id")
    for h in hospitals.itertuples():
        assert cells.loc[h.hospital_id, "geometry"].contains(shapely.Point(h.x, h.y))


def test_cell_is_nearest_hospital_in_straight_line(setup):
    _, finder, hospitals, _, service = setup
    minx, miny, maxx, maxy = graph_boundary(finder).bounds
    rng = random.Random(42)
    checked = 0
    while checked < 200:
        x, y = rng.uniform(minx, maxx), rng.uniform(miny, maxy)
        if not graph_boundary(finder).contains(shapely.Point(x, y)):
            continue
        lat, lon = xy_to_latlon(x, y, finder.crs)
        got = service.locate(lat, lon)["hospital_id"]
        d = (hospitals["x"] - x) ** 2 + (hospitals["y"] - y) ** 2
        assert d[hospitals["hospital_id"] == got].iloc[0] == pytest.approx(d.min())
        checked += 1


def test_route_goes_to_assigned_hospital(setup):
    _, _, hospitals, _, service = setup
    r = service.nearest_hospital_route(20.7337478, -103.454085)  # Tec de Monterrey
    h = r["hospital"]
    assert r["result"].found and r["result"].path[-1] == h["node_id"]
    assert r["distance_m"] > 0 and r["eta_s"] > 0
    assert len(r["coords"]) >= r["result"].num_nodes
    assert not r["fallback"] and r["inside_map"]


def test_network_nearest_is_never_farther_than_voronoi(setup):
    G, _, _, _, service = setup
    rng = random.Random(7)
    for n in rng.sample(sorted(G.nodes), 15):
        lat, lon = G.nodes[n]["y"], G.nodes[n]["x"]
        best = service.nearest_by_network(lat, lon)
        r = service.nearest_hospital_route(lat, lon)
        assert best["cost"] <= r["distance_m"] + 1e-6


def test_outside_map_is_rejected(setup):
    *_, service = setup
    with pytest.raises(OutsideMapError):
        service.locate(19.4326, -99.1332)  # Ciudad de México


def test_build_voronoi_small_example():
    pts = gpd.GeoDataFrame({"hospital_id": [0, 1], "name": ["A", "B"], "x": [0.0, 10.0], "y": [0.0, 0.0]},
                           geometry=[shapely.Point(0, 0), shapely.Point(10, 0)], crs="EPSG:32613")
    square = shapely.box(-10, -10, 20, 10)
    cells = build_voronoi(pts, square).set_index("hospital_id")
    # La frontera es la mediatriz x = 5.
    assert cells.loc[0, "geometry"].bounds[2] == pytest.approx(5)
    assert cells.loc[1, "geometry"].bounds[0] == pytest.approx(5)

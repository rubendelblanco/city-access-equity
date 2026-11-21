import geopandas as gpd
import networkx as nx
import numpy as np
import pytest
from shapely.geometry import Point

from city_resources.network import distance_matrix


def _line_graph() -> nx.MultiDiGraph:
    # Three nodes on a line, 100 m apart, one-way edges (walking ignores direction).
    g = nx.MultiDiGraph()
    for i in range(3):
        g.add_node(i, x=i * 100.0, y=0.0)
    g.add_edge(0, 1, length=100.0)
    g.add_edge(1, 2, length=100.0)
    g.add_node(9, x=1000.0, y=1000.0)  # isolated node
    return g


def test_distances_follow_the_network_and_add_snapping() -> None:
    origins = gpd.GeoSeries([Point(0, 10)])  # 10 m from node 0
    destinations = gpd.GeoSeries([Point(200, 0), Point(100, 5)])
    d = distance_matrix(_line_graph(), origins, destinations)
    np.testing.assert_allclose(d, [[10 + 200, 10 + 100 + 5]])


def test_edges_are_walkable_both_ways() -> None:
    d = distance_matrix(_line_graph(), gpd.GeoSeries([Point(200, 0)]), gpd.GeoSeries([Point(0, 0)]))
    assert d[0, 0] == pytest.approx(200)


def test_unreachable_pairs_are_infinite() -> None:
    d = distance_matrix(
        _line_graph(), gpd.GeoSeries([Point(0, 0)]), gpd.GeoSeries([Point(1000, 1000)])
    )
    assert np.isinf(d[0, 0])


def test_parallel_edges_use_the_shortest_one() -> None:
    # Two streets join nodes 0 and 1; their lengths must not be added up.
    g = _line_graph()
    g.add_edge(0, 1, length=300.0)
    g.add_edge(1, 0, length=150.0)
    d = distance_matrix(g, gpd.GeoSeries([Point(0, 0)]), gpd.GeoSeries([Point(100, 0)]))
    assert d[0, 0] == pytest.approx(100)


def test_result_does_not_depend_on_which_side_is_larger() -> None:
    # More origins than destinations makes Dijkstra start from the destinations.
    origins = gpd.GeoSeries([Point(0, 10), Point(200, 0), Point(100, 3)])
    destinations = gpd.GeoSeries([Point(200, 5)])
    d = distance_matrix(_line_graph(), origins, destinations)
    d_reversed = distance_matrix(_line_graph(), destinations, origins)
    np.testing.assert_allclose(d, [[10 + 200 + 5], [5], [3 + 100 + 5]])
    np.testing.assert_allclose(d, d_reversed.T)

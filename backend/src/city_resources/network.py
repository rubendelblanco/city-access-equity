"""Street network and network distances (D3: distances along streets, not straight lines).

The walking network is downloaded from OpenStreetMap with osmnx and cached
as GraphML. Shortest paths are computed with scipy's sparse Dijkstra, which
is much faster than networkx for many-to-many distances.
"""

import json
from datetime import UTC, datetime
from pathlib import Path

import geopandas as gpd
import networkx as nx
import numpy as np
import osmnx as ox
from numpy.typing import NDArray
from scipy.sparse import coo_array
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from city_resources.sources.download import MANIFEST


def load_walk_graph(area: BaseGeometry, area_crs: str, cache: Path) -> nx.MultiDiGraph:
    """Walking network covering `area`, projected to `area_crs`.

    Downloads it from OpenStreetMap (Overpass API) the first time and caches
    the unprojected graph at `cache`. The download is recorded in the raw
    data manifest, as with any other source.
    """
    if cache.exists():
        graph = ox.load_graphml(cache)
    else:
        polygon = gpd.GeoSeries([area], crs=area_crs).to_crs("EPSG:4326").iloc[0]
        graph = ox.graph_from_polygon(polygon, network_type="walk", simplify=True, retain_all=False)
        cache.parent.mkdir(parents=True, exist_ok=True)
        ox.save_graphml(graph, cache)
        _record_osm_download(cache)
    return ox.project_graph(graph, to_crs=area_crs)


def _record_osm_download(cache: Path) -> None:
    manifest_path = cache.parent / MANIFEST
    manifest = json.loads(manifest_path.read_text("utf-8")) if manifest_path.exists() else {}
    manifest[cache.name] = {
        "url": "OpenStreetMap via Overpass API (osmnx, network_type='walk')",
        "downloaded_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "bytes": cache.stat().st_size,
        "osmnx_version": ox.__version__,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), "utf-8")


def distance_matrix(
    graph: nx.MultiDiGraph,
    origins: gpd.GeoSeries,
    destinations: gpd.GeoSeries,
    *,
    batch_size: int = 32,
) -> NDArray[np.float64]:
    """Shortest walking distance in metres between every origin and destination.

    `graph`, `origins` and `destinations` must share the same projected CRS.
    Each point is snapped to its nearest graph node, and the straight-line
    distance from the point to that node is added at both ends. Pairs with no
    path between them get `np.inf`.
    """
    node_ids = np.array(list(graph.nodes))
    index_of = {node: i for i, node in enumerate(node_ids)}
    coords = np.array([(graph.nodes[n]["x"], graph.nodes[n]["y"]) for n in node_ids])

    # Walking is undirected: an edge can be walked both ways.
    rows, cols, lengths = [], [], []
    for u, v, data in graph.edges(data=True):
        rows.append(index_of[u])
        cols.append(index_of[v])
        lengths.append(data["length"])
    n = len(node_ids)
    adjacency = coo_array((lengths, (rows, cols)), shape=(n, n)).tocsr()

    tree = cKDTree(coords)
    o_snap, o_idx = tree.query(np.column_stack([origins.x, origins.y]))
    d_snap, d_idx = tree.query(np.column_stack([destinations.x, destinations.y]))

    result = np.empty((len(origins), len(destinations)))
    for start in range(0, len(origins), batch_size):
        batch = slice(start, start + batch_size)
        # (batch, n) distances from each origin node to every node
        dist = dijkstra(adjacency, directed=False, indices=o_idx[batch])
        result[batch] = dist[:, d_idx]
    return result + o_snap[:, None] + d_snap[None, :]

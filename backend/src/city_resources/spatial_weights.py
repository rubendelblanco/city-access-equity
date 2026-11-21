"""Spatial weights from polygons (D16). The statistics that use them live in
`city_resources.models.autocorrelation`, which knows nothing about geometry."""

import geopandas as gpd
import numpy as np
from scipy.sparse import coo_array, csr_array


def queen_contiguity(geometries: gpd.GeoSeries) -> csr_array:
    """Binary contiguity matrix: c_ik = 1 when polygons i != k share at least
    one boundary point (queen criterion), 0 otherwise.

    Assumes a clean partition (neighbouring polygons share their vertices),
    as with official boundary files.
    """
    polygons = gpd.GeoDataFrame(geometry=geometries.reset_index(drop=True))
    pairs = gpd.sjoin(polygons, polygons, predicate="intersects")
    rows = pairs.index.to_numpy()
    cols = pairs["index_right"].to_numpy()
    keep = rows != cols
    n = len(polygons)
    ones = np.ones(keep.sum())
    return coo_array((ones, (rows[keep], cols[keep])), shape=(n, n)).tocsr()

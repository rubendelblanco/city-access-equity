"""Accessibility under the official assignment of zones to facilities.

Implements section 1.8 of docs/metodologia.md. Pure functions on arrays: no
I/O, no geometry, no knowledge of the city.

Notation (as in the methodology):
    P   (n,)  demand of each unit i (census section)
    S   (m,)  capacity of each facility j
    g         group: connected component of the graph linking zones and the
              facilities that serve them
"""

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.sparse import coo_array
from scipy.sparse.csgraph import connected_components


def link_groups(
    n_zones: int, n_facilities: int, zone_index: ArrayLike, facility_index: ArrayLike
) -> tuple[NDArray[np.int64], NDArray[np.int64]]:
    """Group zones and facilities that share links (section 1.8).

    Each pair (zone_index[k], facility_index[k]) says that the facility serves
    the zone. Returns the group of every zone and of every facility; a zone or
    facility without links forms a group of its own.
    """
    zi = np.asarray(zone_index, dtype=np.int64)
    fi = np.asarray(facility_index, dtype=np.int64)
    if zi.shape != fi.shape or zi.ndim != 1:
        raise ValueError("zone_index and facility_index must be 1-D of the same length")
    size = n_zones + n_facilities
    graph = coo_array((np.ones(len(zi)), (zi, n_zones + fi)), shape=(size, size))
    _, labels = connected_components(graph, directed=False)
    return labels[:n_zones], labels[n_zones:]


def pooled_accessibility(
    demand: ArrayLike, supply: ArrayLike, unit_group: ArrayLike, facility_group: ArrayLike
) -> NDArray[np.float64]:
    """A_i = sum_{j in g(i)} S_j / sum_{k in g(i)} P_k (section 1.8).

    Every unit gets the supply of its group divided by the demand of its
    group. A group with no demand gives 0. Supply is conserved:
    sum_i P_i A_i equals the supply of the groups that have demand.
    """
    p = np.asarray(demand, dtype=np.float64)
    s = np.asarray(supply, dtype=np.float64)
    ug = np.asarray(unit_group, dtype=np.int64)
    fg = np.asarray(facility_group, dtype=np.int64)
    if p.shape != ug.shape or s.shape != fg.shape or p.ndim != 1 or s.ndim != 1:
        raise ValueError("demand/unit_group and supply/facility_group must be 1-D pairs")
    if (p < 0).any() or (s < 0).any():
        raise ValueError("demand and supply must be non-negative")
    size = int(max(ug.max(initial=-1), fg.max(initial=-1))) + 1
    group_demand = np.bincount(ug, weights=p, minlength=size)
    group_supply = np.bincount(fg, weights=s, minlength=size)
    ratio = np.divide(group_supply, group_demand, out=np.zeros(size), where=group_demand > 0)
    return ratio[ug]

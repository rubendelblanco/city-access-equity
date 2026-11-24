"""Location of new facilities next to an existing network (expansion).

Implements sections 3.0-3.3 of docs/metodologia.md. Pure functions on
arrays: no I/O, no geometry, no knowledge of the city.

Notation (as in the methodology):
    P  (n,)    population of each demand unit i
    D  (n,)    distance from i to its nearest existing facility
    d  (n, m)  distance from i to each candidate site c
    k          number of new facilities to open

Exact solutions use mixed integer programming (scipy's `milp`, HiGHS): only
the opening variables x_c are integer, since for a fixed x the best
assignment or coverage is already integral. Both objectives are monotone, so
opening "at most k" sites gives the same optimum as "exactly k". Sites that
add nothing are not opened, so fewer than k are opened only when no further
site improves the objective.
"""

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_array

# Relative MIP gap the exact solver must reach (HiGHS default is 1e-4).
MIP_GAP = 1e-6


@dataclass(frozen=True)
class LocationResult:
    opened: NDArray[np.int64]
    """Indices of the candidate sites opened (in opening order for the greedy
    method, ascending for the exact one)."""
    gain: float
    """Improvement over the existing network: population newly covered (MCLP)
    or reduction of sum_i P_i * distance (p-median)."""


def coverage_gain(
    population: ArrayLike,
    current_distance: ArrayLike,
    candidate_distance: ArrayLike,
    opened: ArrayLike,
    d0: float,
) -> float:
    """Population with no facility within `d0` now and with one of `opened` within it."""
    p, big_d, d = _check(population, current_distance, candidate_distance)
    opened = np.asarray(opened, dtype=np.int64)
    if opened.size == 0:
        return 0.0
    newly = (big_d > d0) & (d[:, opened] <= d0).any(axis=1)
    return float(p[newly].sum())


def distance_gain(
    population: ArrayLike,
    current_distance: ArrayLike,
    candidate_distance: ArrayLike,
    opened: ArrayLike,
) -> float:
    """Reduction of sum_i P_i * (distance to the nearest facility) after opening `opened`."""
    p, big_d, d = _check(population, current_distance, candidate_distance)
    opened = np.asarray(opened, dtype=np.int64)
    if opened.size == 0:
        return 0.0
    savings = np.maximum(big_d - d[:, opened].min(axis=1), 0.0)
    return float(p @ savings)


def max_coverage(
    population: ArrayLike,
    current_distance: ArrayLike,
    candidate_distance: ArrayLike,
    k: int,
    d0: float,
) -> LocationResult:
    """Exact MCLP with the existing network fixed (section 3.2).

    max sum_{i in U} P_i z_i  s.t.  z_i <= sum_{c in N_i} x_c,  sum_c x_c = k,
    with U the units with no facility within d0 and N_i the candidates within
    d0 of i.
    """
    p, big_d, d = _check(population, current_distance, candidate_distance)
    _check_k(k)
    uncovered = np.flatnonzero((big_d > d0) & (p > 0))
    reach = d[uncovered] <= d0  # (u, m)
    useful = np.flatnonzero(reach.any(axis=0))
    if uncovered.size == 0 or useful.size == 0:
        return LocationResult(np.array([], dtype=np.int64), 0.0)
    reach = reach[:, useful]
    n_x, n_z = useful.size, uncovered.size

    # Variables: [x (n_x), z (n_z)]; minimize -sum P_i z_i.
    cost = np.concatenate([np.zeros(n_x), -p[uncovered]])
    rows, cols = np.nonzero(reach)
    # z_i - sum_{c in N_i} x_c <= 0
    a_cover = coo_array(
        (
            np.concatenate([np.ones(n_z), -np.ones(rows.size)]),
            (np.concatenate([np.arange(n_z), rows]), np.concatenate([n_x + np.arange(n_z), cols])),
        ),
        shape=(n_z, n_x + n_z),
    )
    a_count = coo_array(
        (np.ones(n_x), (np.zeros(n_x, dtype=int), np.arange(n_x))), shape=(1, n_x + n_z)
    )
    x = _solve(
        cost,
        [LinearConstraint(a_cover, -np.inf, 0), LinearConstraint(a_count, -np.inf, k)],
        n_x,
    )
    opened = _drop_useless(np.sort(useful[x]), lambda s: coverage_gain(p, big_d, d, s, d0))
    return LocationResult(opened, coverage_gain(p, big_d, d, opened, d0))


def p_median(
    population: ArrayLike,
    current_distance: ArrayLike,
    candidate_distance: ArrayLike,
    k: int,
) -> LocationResult:
    """Exact p-median with the existing network fixed (section 3.1).

    max sum_i sum_{c in C_i} P_i (D_i - d_ic) y_ic  s.t.  sum_c y_ic <= 1,
    y_ic <= x_c,  sum_c x_c = k, with C_i the candidates closer to i than its
    nearest existing facility. Equivalent to minimizing the total weighted
    distance.
    """
    p, big_d, d = _check(population, current_distance, candidate_distance)
    _check_k(k)
    rows, cands = np.nonzero((d < big_d[:, None]) & (p[:, None] > 0))
    if rows.size == 0:
        return LocationResult(np.array([], dtype=np.int64), 0.0)
    useful, cols = np.unique(cands, return_inverse=True)
    n_x, n_y = useful.size, rows.size
    gains = p[rows] * (big_d[rows] - d[rows, cands])

    # Variables: [x (n_x), y (n_y)]; minimize -sum g_ic y_ic.
    cost = np.concatenate([np.zeros(n_x), -gains])
    y = n_x + np.arange(n_y)
    # sum_c y_ic <= 1 for each unit i (rows renumbered to the units that appear)
    units, unit_row = np.unique(rows, return_inverse=True)
    a_assign = coo_array((np.ones(n_y), (unit_row, y)), shape=(units.size, n_x + n_y))
    # y_ic - x_c <= 0
    a_open = coo_array(
        (
            np.concatenate([np.ones(n_y), -np.ones(n_y)]),
            (np.concatenate([np.arange(n_y), np.arange(n_y)]), np.concatenate([y, cols])),
        ),
        shape=(n_y, n_x + n_y),
    )
    a_count = coo_array(
        (np.ones(n_x), (np.zeros(n_x, dtype=int), np.arange(n_x))), shape=(1, n_x + n_y)
    )
    x = _solve(
        cost,
        [
            LinearConstraint(a_assign, -np.inf, 1),
            LinearConstraint(a_open, -np.inf, 0),
            LinearConstraint(a_count, -np.inf, k),
        ],
        n_x,
    )
    opened = _drop_useless(np.sort(useful[x]), lambda s: distance_gain(p, big_d, d, s))
    return LocationResult(opened, distance_gain(p, big_d, d, opened))


def greedy_max_coverage(
    population: ArrayLike,
    current_distance: ArrayLike,
    candidate_distance: ArrayLike,
    k: int,
    d0: float,
) -> LocationResult:
    """Greedy MCLP (section 3.3): open, one at a time, the site that covers
    the most population still uncovered. Ties go to the lowest index."""
    p, big_d, d = _check(population, current_distance, candidate_distance)
    _check_k(k)
    reach = d <= d0
    weight = np.where(big_d > d0, p, 0.0)
    opened: list[int] = []
    for _ in range(k):
        gains = weight @ reach
        best = int(np.argmax(gains))
        if gains[best] <= 0:
            break
        opened.append(best)
        weight = np.where(reach[:, best], 0.0, weight)
    result = np.array(opened, dtype=np.int64)
    return LocationResult(result, coverage_gain(p, big_d, d, result, d0))


def greedy_p_median(
    population: ArrayLike,
    current_distance: ArrayLike,
    candidate_distance: ArrayLike,
    k: int,
) -> LocationResult:
    """Greedy p-median (section 3.3): open, one at a time, the site that most
    reduces the total weighted distance. Ties go to the lowest index."""
    p, big_d, d = _check(population, current_distance, candidate_distance)
    _check_k(k)
    current = big_d.copy()
    opened: list[int] = []
    for _ in range(k):
        gains = p @ np.maximum(current[:, None] - d, 0.0)
        best = int(np.argmax(gains))
        if gains[best] <= 0:
            break
        opened.append(best)
        current = np.minimum(current, d[:, best])
    result = np.array(opened, dtype=np.int64)
    return LocationResult(result, distance_gain(p, big_d, d, result))


def _drop_useless(opened: NDArray[np.int64], gain) -> NDArray[np.int64]:
    """Remove sites the solver opened although they add nothing (with "at
    most k", an optimum may include sites of zero marginal gain)."""
    total = gain(opened)
    for site in opened[::-1]:
        rest = opened[opened != site]
        if gain(rest) >= total:
            opened = rest
    return opened


def _solve(cost: np.ndarray, constraints: list, n_integer: int) -> NDArray[np.bool_]:
    """Solve the MILP with binary x (the first `n_integer` variables) and
    continuous [0, 1] others; return x as booleans."""
    integrality = np.zeros(cost.size)
    integrality[:n_integer] = 1
    res = milp(
        cost,
        constraints=constraints,
        integrality=integrality,
        bounds=Bounds(0, 1),
        options={"mip_rel_gap": MIP_GAP},
    )
    if not res.success:
        raise RuntimeError(f"The location model could not be solved: {res.message}")
    return res.x[:n_integer] > 0.5


def _check(population, current_distance, candidate_distance):
    p = np.asarray(population, dtype=np.float64)
    big_d = np.asarray(current_distance, dtype=np.float64)
    d = np.asarray(candidate_distance, dtype=np.float64)
    if p.ndim != 1 or big_d.shape != p.shape or d.ndim != 2 or d.shape[0] != p.size:
        raise ValueError("Expected population (n,), current distance (n,) and candidates (n, m)")
    if (p < 0).any() or np.isnan(p).any():
        raise ValueError("Population must be non-negative")
    if not np.isfinite(big_d).all():
        raise ValueError("Every demand unit must reach an existing facility")
    if np.isnan(d).any() or (d < 0).any():
        raise ValueError("Candidate distances must be non-negative (inf if unreachable)")
    return p, big_d, d


def _check_k(k: int) -> None:
    if k < 1:
        raise ValueError("k must be at least 1")

"""Spatial autocorrelation: global Moran's I and LISA (local Moran's I).

Implements section 2.2 of docs/metodologia.md. Pure functions on arrays and
sparse weight matrices: no geometry, no knowledge of the city. Building the
contiguity matrix from polygons is done outside this package.

Notation (as in the methodology):
    A    (n,)    value of each zone (e.g. accessibility)
    z    (n,)    deviations from the unweighted mean, z_i = A_i - mean(A)
    W    (n, n)  spatial weights, w_ii = 0, usually row-standardized
    lag  (n,)    spatial lag, lag_i = sum_k w_ik z_k
"""

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.sparse import csr_array, diags_array, sparray

DEFAULT_PERMUTATIONS = 999
DEFAULT_ALPHA = 0.05

HIGH_HIGH = "high-high"
LOW_LOW = "low-low"
HIGH_LOW = "high-low"
LOW_HIGH = "low-high"
NOT_SIGNIFICANT = "not_significant"
CLUSTERS = (HIGH_HIGH, LOW_LOW, HIGH_LOW, LOW_HIGH, NOT_SIGNIFICANT)


@dataclass(frozen=True)
class MoranResult:
    i: float  # Moran's I
    expected: float  # E[I] = -1 / (n - 1) under no autocorrelation
    p_value: float  # permutation pseudo p-value


@dataclass(frozen=True)
class LocalMoranResult:
    local_i: NDArray[np.float64]  # I_i
    lag: NDArray[np.float64]  # sum_k w_ik z_k
    p_value: NDArray[np.float64]  # conditional permutation pseudo p-values
    cluster: NDArray[np.str_]  # one of CLUSTERS


def row_standardize(contiguity: sparray) -> csr_array:
    """w_ik = c_ik / sum_l c_il. Rows with no neighbours stay at zero."""
    c = csr_array(contiguity, dtype=np.float64)
    row_sums = np.asarray(c.sum(axis=1)).ravel()
    inverse = np.divide(1.0, row_sums, out=np.zeros_like(row_sums), where=row_sums > 0)
    return csr_array(diags_array(inverse) @ c)


def moran(
    values: ArrayLike,
    weights: sparray,
    *,
    permutations: int = DEFAULT_PERMUTATIONS,
    rng: np.random.Generator | None = None,
) -> MoranResult:
    """Global Moran's I with a permutation pseudo p-value (section 2.2).

    I = (n / S0) * sum_i sum_k w_ik z_i z_k / sum_i z_i^2
    """
    z, w = _prepare(values, weights)
    n = len(z)
    expected = -1.0 / (n - 1)
    if not (z**2).sum() > 0:
        return MoranResult(i=np.nan, expected=expected, p_value=np.nan)
    rng = rng or np.random.default_rng()

    s0 = w.sum()
    observed = _global_i(z, w, s0)
    simulated = np.array([_global_i(rng.permutation(z), w, s0) for _ in range(permutations)])
    return MoranResult(i=observed, expected=expected, p_value=_pseudo_p_value(observed, simulated))


def local_moran(
    values: ArrayLike,
    weights: sparray,
    *,
    permutations: int = DEFAULT_PERMUTATIONS,
    alpha: float = DEFAULT_ALPHA,
    rng: np.random.Generator | None = None,
) -> LocalMoranResult:
    """LISA: local Moran's I, conditional permutation p-values and clusters (section 2.2).

    I_i = (z_i / m2) * sum_k w_ik z_k, with m2 = sum_i z_i^2 / n.
    """
    z, w = _prepare(values, weights)
    n = len(z)
    m2 = (z**2).sum() / n
    lag = w @ z
    if not m2 > 0:
        nan = np.full(n, np.nan)
        return LocalMoranResult(
            local_i=nan, lag=lag, p_value=nan, cluster=np.full(n, NOT_SIGNIFICANT)
        )
    rng = rng or np.random.default_rng()
    local_i = z * lag / m2

    # Conditional permutation: keep z_i fixed and give the neighbours of i
    # values drawn without replacement from the other n - 1 zones. As in
    # PySAL, the same random draws are shared by all zones (a draw from
    # 0..n-2 is shifted by one when it reaches i, so that i is excluded).
    neighbours = np.diff(w.indptr)
    draws = np.array([rng.permutation(n - 1)[: neighbours.max()] for _ in range(permutations)])
    p_value = np.full(n, np.nan)
    for i in range(n):
        k = neighbours[i]
        if k == 0:
            continue
        others = draws[:, :k]
        others = others + (others >= i)
        row_weights = w.data[w.indptr[i] : w.indptr[i + 1]]
        simulated = z[i] * (z[others] @ row_weights) / m2
        p_value[i] = _pseudo_p_value(local_i[i], simulated)

    significant = p_value <= alpha  # NaN compares as False
    cluster = np.full(n, NOT_SIGNIFICANT, dtype=object)
    cluster[significant & (z > 0) & (lag > 0)] = HIGH_HIGH
    cluster[significant & (z < 0) & (lag < 0)] = LOW_LOW
    cluster[significant & (z > 0) & (lag < 0)] = HIGH_LOW
    cluster[significant & (z < 0) & (lag > 0)] = LOW_HIGH
    return LocalMoranResult(local_i=local_i, lag=lag, p_value=p_value, cluster=cluster.astype(str))


def max_influence(values: ArrayLike) -> float:
    """Largest share of a single zone in sum_i z_i^2 (robustness, section 2.2).

    A large share means that one zone alone can move Moran's I.
    """
    a = np.asarray(values, dtype=np.float64)
    z2 = (a - a.mean()) ** 2
    total = z2.sum()
    return float(z2.max() / total) if total > 0 else np.nan


def _prepare(values: ArrayLike, weights: sparray) -> tuple[NDArray[np.float64], csr_array]:
    a = np.asarray(values, dtype=np.float64)
    w = csr_array(weights, dtype=np.float64)
    if a.ndim != 1 or w.shape != (len(a), len(a)):
        raise ValueError("values must be 1-D and weights square with the same size")
    if len(a) < 3:
        raise ValueError("at least three zones are needed")
    if w.diagonal().any():
        raise ValueError("a zone cannot be its own neighbour (w_ii must be 0)")
    w.sort_indices()
    return a - a.mean(), w


def _global_i(z: NDArray[np.float64], w: csr_array, s0: float) -> float:
    return float(len(z) / s0 * (z @ (w @ z)) / (z @ z))


def _pseudo_p_value(observed: float, simulated: NDArray[np.float64]) -> float:
    """(M + 1) / (R + 1), counting M in the tail where the observed value falls."""
    r = len(simulated)
    m = int((simulated >= observed).sum())
    if m > r / 2:
        m = r - m
    return (m + 1) / (r + 1)

"""Inequality measures. Implements section 2.1 of docs/metodologia.md."""

import numpy as np
from numpy.typing import ArrayLike


def weighted_gini(values: ArrayLike, weights: ArrayLike) -> float:
    """Population-weighted Gini index (section 2.1).

    G = sum_i sum_k P_i P_k |A_i - A_k| / (2 P^2 mean_A),
    with P = sum_i P_i and mean_A = sum_i P_i A_i / P.

    0 means everybody has the same value; values close to 1 mean the total is
    concentrated in a small share of the population.
    """
    a = np.asarray(values, dtype=np.float64)
    p = np.asarray(weights, dtype=np.float64)
    if a.shape != p.shape:
        raise ValueError("values and weights must have the same shape")
    if (p < 0).any() or (a < 0).any():
        raise ValueError("values and weights must be non-negative")
    total = p.sum()
    mean = (p * a).sum() / total
    if mean == 0:
        return 0.0
    # O(n^2) is fine for the number of zones we handle (hundreds to thousands).
    diffs = np.abs(a[:, None] - a[None, :])
    return float((p[:, None] * p[None, :] * diffs).sum() / (2 * total**2 * mean))

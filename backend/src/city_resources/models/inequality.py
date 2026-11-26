"""Inequality measures. Implements sections 2.1 (Gini), 2.3 (income-related
inequality) and 2.4 (access by population group) of docs/metodologia.md."""

from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.stats import rankdata


def weighted_gini(values: ArrayLike, weights: ArrayLike) -> float:
    """Population-weighted Gini index (section 2.1).

    G = sum_i sum_k P_i P_k |A_i - A_k| / (2 P^2 mean_A),
    with P = sum_i P_i and mean_A = sum_i P_i A_i / P.

    0 means everybody has the same value; values close to 1 mean the total is
    concentrated in a small share of the population.

    Computed in O(n log n) by sorting (section 3.4): with the units in
    ascending order of A and P_i^< / P_i^> the weight before / after unit i,
    G = sum_i P_i A_i (P_i^< - P_i^>) / (P^2 mean_A). Ties add nothing to
    either form, so their order does not matter.
    """
    a = np.asarray(values, dtype=np.float64)
    p = np.asarray(weights, dtype=np.float64)
    if a.shape != p.shape or a.ndim != 1:
        raise ValueError("values and weights must be 1-D with the same shape")
    if (p < 0).any() or (a < 0).any():
        raise ValueError("values and weights must be non-negative")
    order = np.argsort(a, kind="stable")
    a, p = a[order], p[order]
    cumulative = np.cumsum(p)
    total = cumulative[-1]
    mean = (p @ a) / total
    if mean == 0:
        return 0.0
    before = cumulative - p
    after = total - cumulative
    return float((p * a) @ (before - after) / (total**2 * mean))


def _check_weighted(values: ArrayLike, weights: ArrayLike) -> tuple[NDArray, NDArray]:
    a = np.asarray(values, dtype=np.float64)
    p = np.asarray(weights, dtype=np.float64)
    if a.ndim != 1 or a.shape != p.shape:
        raise ValueError("values and weights must be 1-D arrays of the same shape")
    if (p < 0).any():
        raise ValueError("weights must be non-negative")
    if p.sum() == 0:
        raise ValueError("weights must not all be zero")
    if np.isnan(a).any():
        raise ValueError("values must not contain NaN")
    return a, p


def fractional_rank(ranking: ArrayLike, weights: ArrayLike) -> NDArray[np.float64]:
    """Population-weighted fractional rank of each unit (section 2.3).

    R_i = (sum of P_k with Y_k < Y_i + half the sum of P_k with Y_k = Y_i) / P,
    so tied units share a rank and the weighted mean of R is exactly 1/2.
    """
    y, p = _check_weighted(ranking, weights)
    order = np.argsort(y, kind="stable")
    sorted_y = y[order]
    # Total weight of each block of tied values, and the weight below it.
    starts = np.flatnonzero(np.r_[True, sorted_y[1:] != sorted_y[:-1]])
    block_weight = np.add.reduceat(p[order], starts)
    below = np.cumsum(block_weight) - block_weight
    block_rank = (below + block_weight / 2) / p.sum()
    block_of_sorted = np.repeat(np.arange(len(starts)), np.diff(np.r_[starts, len(y)]))
    rank = np.empty_like(y)
    rank[order] = block_rank[block_of_sorted]
    return rank


def concentration_index(values: ArrayLike, ranking: ArrayLike, weights: ArrayLike) -> float:
    """Concentration index of `values` ranked by `ranking` (section 2.3).

    C = 2 / (P mean_A) * sum_i P_i (A_i - mean_A) (R_i - 1/2), with R the
    weighted fractional rank by `ranking`. Positive when the values are
    concentrated among units ranked high (for example, the better-off), negative
    when they are concentrated among those ranked low. NaN when the mean is 0.
    """
    a, p = _check_weighted(values, weights)
    rank = fractional_rank(ranking, p)
    total = p.sum()
    mean = (p * a).sum() / total
    if mean == 0:
        return float("nan")
    return float(2 * (p * (a - mean) * (rank - 0.5)).sum() / (total * mean))


def quantile_groups(ranking: ArrayLike, weights: ArrayLike, n_groups: int = 5) -> NDArray[np.int_]:
    """Quantile group of each unit by `ranking` (section 2.3), 0-based.

    Unit i goes to group ceil(n_groups * R_i) (1-based), R being its weighted
    fractional rank. Units are not split, so each group holds roughly, not
    exactly, 1 / n_groups of the total weight.
    """
    rank = fractional_rank(ranking, weights)
    return np.clip(np.ceil(n_groups * rank).astype(int), 1, n_groups) - 1


def quantile_means(
    values: ArrayLike, ranking: ArrayLike, weights: ArrayLike, n_groups: int = 5
) -> NDArray[np.float64]:
    """Weighted mean of `values` in each quantile group of `ranking` (section 2.3).

    Groups as in `quantile_groups`; returns the n_groups weighted means, lowest
    group first (NaN for a group that gets no unit).
    """
    a, p = _check_weighted(values, weights)
    group = quantile_groups(ranking, p, n_groups)
    weight = np.bincount(group, weights=p, minlength=n_groups)
    weighted_sum = np.bincount(group, weights=p * a, minlength=n_groups)
    return np.divide(weighted_sum, weight, out=np.full(n_groups, np.nan), where=weight > 0)


def group_mean_ratio(values: ArrayLike, group_weights: ArrayLike, weights: ArrayLike) -> float:
    """Mean of `values` for a population group over the mean for everybody (section 2.4).

    (sum_i P_ig A_i / sum_i P_ig) / (sum_i P_i A_i / sum_i P_i). Below 1 when
    the group lives, on average, in units with lower values. NaN when the group
    is empty or the overall mean is 0.
    """
    a, p = _check_weighted(values, weights)
    g = np.asarray(group_weights, dtype=np.float64)
    if g.shape != a.shape:
        raise ValueError("group_weights must have the same shape as values")
    if (g < 0).any() or (g > p).any():
        raise ValueError("group weights must be between 0 and the total weights")
    overall = (p * a).sum() / p.sum()
    if g.sum() == 0 or overall == 0:
        return float("nan")
    return float((g * a).sum() / g.sum() / overall)


@dataclass(frozen=True)
class IncomeStatistics:
    """Section 2.3 statistics of several indicators, one value per indicator."""

    concentration: NDArray[np.float64]
    """Concentration index C (NaN when the mean is 0)."""
    quantile_ratio: NDArray[np.float64]
    """Mean of the lowest quantile group over the mean of the highest."""
    spearman: NDArray[np.float64]
    """Unweighted Spearman correlation with the ranking variable."""


def income_statistics(
    values: ArrayLike, ranking: ArrayLike, weights: ArrayLike, n_groups: int = 5
) -> IncomeStatistics:
    """Concentration index, quantile ratio and Spearman correlation of every
    column of `values` (units x indicators) against `ranking` (section 2.3).

    The same as `concentration_index`, `quantile_means` and an unweighted
    Spearman correlation column by column, but computing the ranks once, so
    that the bootstrap of section 2.3 is affordable.
    """
    y, p = _check_weighted(ranking, weights)
    a = np.asarray(values, dtype=np.float64)
    if a.ndim == 1:
        a = a[:, None]
    if a.ndim != 2 or a.shape[0] != y.size:
        raise ValueError("values must have one row per unit")
    if np.isnan(a).any():
        raise ValueError("values must not contain NaN")
    rank = fractional_rank(y, p)
    total = p.sum()
    mean = p @ a / total
    covariance = (p * (rank - 0.5)) @ (a - mean)
    nan = np.full(a.shape[1], np.nan)
    concentration = np.divide(2 * covariance, total * mean, out=nan.copy(), where=mean != 0)

    group = np.clip(np.ceil(n_groups * rank).astype(int), 1, n_groups) - 1
    group_weight = np.bincount(group, weights=p, minlength=n_groups)
    group_sum = np.zeros((n_groups, a.shape[1]))
    np.add.at(group_sum, group, p[:, None] * a)
    low, high = group_sum[0] / group_weight[0], group_sum[-1] / group_weight[-1]
    quantile_ratio = np.divide(low, high, out=nan.copy(), where=high != 0)

    ranked_y = rankdata(y)
    ranked_a = rankdata(a, axis=0)
    dy = ranked_y - ranked_y.mean()
    da = ranked_a - ranked_a.mean(axis=0)
    norm = np.sqrt((dy**2).sum() * (da**2).sum(axis=0))
    spearman = np.divide(dy @ da, norm, out=nan.copy(), where=norm > 0)
    return IncomeStatistics(concentration, quantile_ratio, spearman)


def cluster_bootstrap(
    clusters: ArrayLike, n_replicates: int, rng: np.random.Generator
) -> Iterator[NDArray[np.intp]]:
    """Unit indices of each cluster bootstrap replicate (section 2.3).

    Each replicate draws as many clusters as there are, with replacement, and
    takes all the units of every drawn cluster (repeated as often as it is
    drawn).
    """
    labels = np.unique(np.asarray(clusters), return_inverse=True)[1]
    if labels.size == 0 or n_replicates < 1:
        raise ValueError("Need at least one unit and one replicate")
    order = np.argsort(labels, kind="stable")
    members = np.split(order, np.flatnonzero(np.diff(labels[order])) + 1)
    for _ in range(n_replicates):
        drawn = rng.integers(0, len(members), len(members))
        yield np.concatenate([members[c] for c in drawn])


def percentile_interval(replicates: ArrayLike, level: float = 0.95) -> NDArray[np.float64]:
    """Percentile bootstrap interval (section 2.3): lower and upper bounds
    along the first axis of `replicates` (replicates x statistics)."""
    if not 0 < level < 1:
        raise ValueError("level must be between 0 and 1")
    tail = (1 - level) / 2
    return np.quantile(np.asarray(replicates, dtype=np.float64), [tail, 1 - tail], axis=0)


def bootstrap_p_value(replicates: ArrayLike, null: float) -> NDArray[np.float64]:
    """Two-sided bootstrap p-value of `null` (section 2.3):
    min(1, 2 / B * min(#{T* <= null}, #{T* >= null})), along the first axis."""
    t = np.asarray(replicates, dtype=np.float64)
    below = (t <= null).sum(axis=0)
    above = (t >= null).sum(axis=0)
    return np.minimum(1.0, 2 * np.minimum(below, above) / t.shape[0])

"""Validation of the 2SFCA against the population assigned to each facility.

Implements section 1.6 of docs/metodologia.md. Pure functions on arrays: no
I/O, no geometry, no knowledge of the city.

Notation (as in the methodology):
    D  (m,)   demand the model attributes to each facility, sum_k P_k W(d_kj)
    N  (m,)   population actually assigned to each facility (reference)
"""

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.stats import spearmanr


@dataclass(frozen=True)
class ValidationResult:
    spearman: float
    """Spearman rank correlation between the model and the reference."""
    median_abs_log_ratio: float
    """median_j |ln(D~_j / N_j)|, with D rescaled to the total of N."""
    n: int
    """Facilities compared (those with a reference value)."""

    @property
    def typical_relative_error(self) -> float:
        """exp(median |log ratio|) - 1: the median log ratio read as a relative error."""
        return float(np.expm1(self.median_abs_log_ratio))


def nearest_allocation(demand: ArrayLike, distances: ArrayLike) -> NDArray[np.float64]:
    """N^_j: demand of the zones whose nearest facility is j (section 1.6).

    Each zone goes whole to the facility at the smallest distance. Zones that
    reach no facility (every distance is `np.inf`) are left out.
    """
    p = np.asarray(demand, dtype=np.float64)
    d = np.asarray(distances, dtype=np.float64)
    if d.ndim != 2 or d.shape[0] != p.size:
        raise ValueError(f"distances must have {p.size} rows, got shape {d.shape}")
    reachable = np.isfinite(d).any(axis=1)
    nearest = d[reachable].argmin(axis=1)
    return np.bincount(nearest, weights=p[reachable], minlength=d.shape[1])


def compare_with_reference(model: ArrayLike, reference: ArrayLike) -> ValidationResult:
    """Spearman correlation and typical relative error of `model` against
    `reference` (section 1.6). Facilities where the reference is NaN are left out.

    The model is rescaled to the total of the reference before taking log
    ratios, because overlapping catchments count people more than once.
    A facility with model value 0 has an infinite log ratio.
    """
    x = np.asarray(model, dtype=np.float64)
    y = np.asarray(reference, dtype=np.float64)
    if x.shape != y.shape or x.ndim != 1:
        raise ValueError("model and reference must be 1-D of the same length")
    keep = ~np.isnan(y)
    x, y = x[keep], y[keep]
    if len(x) < 3:
        raise ValueError("at least three facilities with a reference value are needed")
    if (x < 0).any() or (y <= 0).any():
        raise ValueError("model must be non-negative and reference positive")
    scaled = x * y.sum() / x.sum()
    with np.errstate(divide="ignore"):
        log_ratio = np.abs(np.log(scaled / y))
    return ValidationResult(
        spearman=float(spearmanr(x, y).statistic),
        median_abs_log_ratio=float(np.median(log_ratio)),
        n=len(x),
    )

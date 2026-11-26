"""Demand weighted by age (section 1.10 of docs/metodologia.md).

Pure functions on arrays: no I/O, no knowledge of the city or of the data
source. Groups are children (0-13, seen by paediatrics), adults (14-64) and
older people (65 and over).
"""

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.optimize import nnls

GROUPS = ("children", "adults", "older")


@dataclass(frozen=True)
class VisitRates:
    """Visits per person and year of each group (f_g)."""

    children: float
    adults: float
    older: float
    r_squared: float
    """Fit of the adults/older regression on the family medicine visits."""
    facilities: int
    """Facilities used in the estimate."""

    def as_array(self) -> NDArray[np.float64]:
        return np.array([self.children, self.adults, self.older])


def estimate_visit_rates(
    children: ArrayLike,
    adults: ArrayLike,
    older: ArrayLike,
    paediatric_visits: ArrayLike,
    family_visits: ArrayLike,
) -> VisitRates:
    """Visit rates per group from facility totals (section 1.10).

    Children: sum of paediatric visits / sum of children, since paediatrics
    only sees children. Adults and older people: non-negative least squares,
    without intercept, of each facility's family medicine visits on its
    adults and older people.
    """
    n_c, n_a, n_o, v_p, v_f = (
        np.asarray(x, dtype=np.float64)
        for x in (children, adults, older, paediatric_visits, family_visits)
    )
    if not (n_c.shape == n_a.shape == n_o.shape == v_p.shape == v_f.shape) or n_c.ndim != 1:
        raise ValueError("Expected 1-D arrays of the same length, one value per facility")
    stacked = np.stack([n_c, n_a, n_o, v_p, v_f])
    if not np.isfinite(stacked).all() or (stacked < 0).any():
        raise ValueError("Populations and visits must be finite and non-negative")
    if n_c.sum() == 0 or n_a.size < 2:
        raise ValueError("Need children and at least two facilities")
    design = np.column_stack([n_a, n_o])
    (adults_rate, older_rate), _ = nnls(design, v_f)
    residual = v_f - design @ np.array([adults_rate, older_rate])
    total = ((v_f - v_f.mean()) ** 2).sum()
    return VisitRates(
        children=float(v_p.sum() / n_c.sum()),
        adults=float(adults_rate),
        older=float(older_rate),
        r_squared=float(1 - (residual**2).sum() / total) if total > 0 else 1.0,
        facilities=int(n_c.size),
    )


def demand_weights(rates: ArrayLike, group_population: ArrayLike) -> NDArray[np.float64]:
    """w_g = f_g / mean f, with mean f = sum_g f_g P_g / P (section 1.10), so
    that the weighted demand of the reference population equals its size."""
    f = np.asarray(rates, dtype=np.float64)
    p = np.asarray(group_population, dtype=np.float64)
    if f.shape != p.shape or f.ndim != 1:
        raise ValueError("Expected one rate and one population per group")
    if (f < 0).any() or (p < 0).any():
        raise ValueError("Rates and populations must be non-negative")
    mean = (f @ p) / p.sum()
    if mean <= 0:
        raise ValueError("The mean visit rate must be positive")
    return f / mean


def weighted_demand(group_population: ArrayLike, weights: ArrayLike) -> NDArray[np.float64]:
    """P~_i = sum_g w_g P_ig for each demand unit (rows of `group_population`)."""
    p = np.asarray(group_population, dtype=np.float64)
    w = np.asarray(weights, dtype=np.float64)
    if p.ndim != 2 or p.shape[1] != w.size:
        raise ValueError("Expected a (units, groups) population and one weight per group")
    if (p < 0).any() or (w < 0).any():
        raise ValueError("Populations and weights must be non-negative")
    return p @ w


def pooled_weight(weights: ArrayLike, group_population: ArrayLike) -> float:
    """Weight of a group that pools several groups: sum_g w_g P_g / sum_g P_g.

    Used for the under-18s of the neighbouring sections (section 1.10), which
    pool children (0-13) and part of the adults (14-17)."""
    w = np.asarray(weights, dtype=np.float64)
    p = np.asarray(group_population, dtype=np.float64)
    if w.shape != p.shape or w.ndim != 1 or (p < 0).any() or p.sum() <= 0:
        raise ValueError("Expected one weight and one non-negative population per group")
    return float(w @ p / p.sum())

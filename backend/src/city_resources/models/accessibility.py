"""Two-step floating catchment area (2SFCA) accessibility.

Implements section 1 (1.1-1.4 and 1.7) of docs/metodologia.md, and the fast
evaluation of the 3SFCA with new facilities used in section 3.4. Pure functions on arrays:
no I/O, no geometry, no knowledge of the city.

Notation (as in the methodology):
    P  (n,)   demand (population) of each zone i
    S  (m,)   capacity of each facility j
    d  (n, m) network distance between zone i and facility j
    d0        catchment threshold
    W(d)      distance-decay weight in [0, 1], zero beyond d0
    G         selection weight of the 3SFCA, G_kj = W(d_kj) / sum_l W(d_kl)
"""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy import sparse

type Decay = Callable[[NDArray[np.float64], float], NDArray[np.float64]]


def binary_decay(d: NDArray[np.float64], d0: float) -> NDArray[np.float64]:
    """Classic 2SFCA (section 1.1): W(d) = 1 if d <= d0, else 0."""
    return (d <= d0).astype(np.float64)


def gaussian_decay(d: NDArray[np.float64], d0: float) -> NDArray[np.float64]:
    """Gaussian 2SFCA (section 1.2, Dai 2010).

    W(d) = (exp(-1/2 (d/d0)^2) - exp(-1/2)) / (1 - exp(-1/2)) for d <= d0, else 0.
    W(0) = 1 and W(d0) = 0, so the weight is continuous at the threshold.
    """
    e = np.exp(-0.5)
    with np.errstate(over="ignore", invalid="ignore"):
        w = (np.exp(-0.5 * (d / d0) ** 2) - e) / (1.0 - e)
    return np.where(d <= d0, w, 0.0)


DECAYS: dict[str, Decay] = {"binary": binary_decay, "gaussian": gaussian_decay}


@dataclass(frozen=True)
class AccessibilityResult:
    accessibility: NDArray[np.float64]
    """A_i: supply available per unit of demand in each zone (n,)."""
    supply_ratio: NDArray[np.float64]
    """R_j: supply-to-demand ratio inside each facility's catchment (m,)."""
    catchment_demand: NDArray[np.float64]
    """D_j = sum_k P_k W(d_kj): demand seen by each facility (m,), section 1.6."""


def two_step_fca(
    demand: ArrayLike,
    supply: ArrayLike,
    distances: ArrayLike,
    d0: float,
    decay: Decay = binary_decay,
) -> AccessibilityResult:
    """Compute 2SFCA accessibility (sections 1.1 and 1.2).

    Step 1:  R_j = S_j / sum_k P_k W(d_kj)
    Step 2:  A_i = sum_j R_j W(d_ij)

    A facility with no demand within its catchment gets R_j = 0 (its supply
    reaches nobody). Unreachable pairs can be given as `np.inf`.
    """
    p, s, d = _validate(demand, supply, distances, d0)
    w = decay(d, d0)  # (n, m)
    catchment_demand = p @ w  # (m,) sum_k P_k W(d_kj)
    ratio = np.divide(s, catchment_demand, out=np.zeros_like(s), where=catchment_demand > 0)
    return AccessibilityResult(
        accessibility=w @ ratio, supply_ratio=ratio, catchment_demand=catchment_demand
    )


def three_step_fca(
    demand: ArrayLike,
    supply: ArrayLike,
    distances: ArrayLike,
    d0: float,
    decay: Decay = gaussian_decay,
) -> AccessibilityResult:
    """Compute 3SFCA accessibility (section 1.7, Wan, Zou and Sternberg 2012).

    Step 0:  G_kj = W(d_kj) / sum_l W(d_kl)   (0 if zone k reaches no facility)
    Step 1:  R_j = S_j / sum_k G_kj P_k W(d_kj)
    Step 2:  A_i = sum_j G_ij R_j W(d_ij)

    Each zone's population is split among the facilities it reaches instead of
    being counted in full by each of them, as the 2SFCA does.
    """
    p, s, d = _validate(demand, supply, distances, d0)
    w = decay(d, d0)  # (n, m)
    reach = w.sum(axis=1, keepdims=True)  # (n, 1) sum_l W(d_kl)
    g = np.divide(w, reach, out=np.zeros_like(w), where=reach > 0)
    gw = g * w
    catchment_demand = p @ gw  # (m,) sum_k G_kj P_k W(d_kj)
    ratio = np.divide(s, catchment_demand, out=np.zeros_like(s), where=catchment_demand > 0)
    return AccessibilityResult(
        accessibility=gw @ ratio, supply_ratio=ratio, catchment_demand=catchment_demand
    )


class ExpansionThreeStepFCA:
    """3SFCA after opening some candidate facilities, evaluated fast (section 3.4).

    Same result as `three_step_fca` on the existing facilities plus the
    opened candidates, each with capacity `candidate_supply`, but written with
    Q_kj = W(d_kj)^2 and rho_k = sum_l W(d_kl), since G_kj W(d_kj) = Q_kj / rho_k:

        D_j = sum_k P_k Q_kj / rho_k,   R_j = S_j / D_j,   A_i = sum_j Q_ij R_j / rho_i

    Q is sparse, and opening candidate c only adds its column of Q and
    W(d_kc) to rho_k, so each evaluation is a few sparse products.
    """

    def __init__(
        self,
        demand: ArrayLike,
        supply: ArrayLike,
        distances: ArrayLike,
        candidate_distances: ArrayLike,
        candidate_supply: float,
        d0: float,
        decay: Decay = gaussian_decay,
    ) -> None:
        p, s, d = _validate(demand, supply, distances, d0)
        dc = np.asarray(candidate_distances, dtype=np.float64)
        if dc.ndim != 2 or dc.shape[0] != p.size:
            raise ValueError(f"candidate distances must have {p.size} rows, got {dc.shape}")
        if (dc < 0).any() or np.isnan(dc).any() or candidate_supply < 0:
            raise ValueError("candidate distances and supply must be non-negative")
        w = decay(d, d0)
        wc = decay(dc, d0)
        self._p, self._s, self._s_new = p, s, float(candidate_supply)
        self._reach = w.sum(axis=1)
        self._q = sparse.csr_array(w * w)
        self._q_t = self._q.T.tocsr()
        self._wc = sparse.csc_array(wc)
        self._qc = sparse.csc_array(wc * wc)
        self.candidates = dc.shape[1]

    def accessibility(self, opened: ArrayLike) -> NDArray[np.float64]:
        """A_i (n,) with the candidates `opened` (indices, no repeats) open."""
        opened = np.asarray(opened, dtype=np.int64)
        if opened.size and (
            np.unique(opened).size != opened.size
            or opened.min() < 0
            or opened.max() >= self.candidates
        ):
            raise ValueError("opened must be distinct candidate indices")
        reach = self._reach.copy()
        if opened.size:
            reach += self._wc[:, opened].sum(axis=1)
            q_new = self._qc[:, opened]
        inv = np.divide(1.0, reach, out=np.zeros_like(reach), where=reach > 0)
        x = self._p * inv
        demand = self._q_t @ x
        ratio = np.divide(self._s, demand, out=np.zeros_like(demand), where=demand > 0)
        total = self._q @ ratio
        if opened.size:
            demand_new = q_new.T @ x
            ratio_new = np.divide(
                self._s_new, demand_new, out=np.zeros_like(demand_new), where=demand_new > 0
            )
            total = total + q_new @ ratio_new
        return inv * total


def _validate(
    demand: ArrayLike, supply: ArrayLike, distances: ArrayLike, d0: float
) -> tuple[NDArray[np.float64], NDArray[np.float64], NDArray[np.float64]]:
    p = np.asarray(demand, dtype=np.float64)
    s = np.asarray(supply, dtype=np.float64)
    d = np.asarray(distances, dtype=np.float64)
    if d.shape != (p.size, s.size):
        raise ValueError(f"distances must have shape {(p.size, s.size)}, got {d.shape}")
    if d0 <= 0:
        raise ValueError("d0 must be positive")
    if (p < 0).any() or (s < 0).any() or (d < 0).any():
        raise ValueError("demand, supply and distances must be non-negative")
    return p, s, d


def aggregate_to_zones(
    accessibility: ArrayLike, demand: ArrayLike, zone_of: ArrayLike
) -> tuple[NDArray, NDArray[np.float64], NDArray[np.float64]]:
    """Population-weighted mean accessibility of each zone (section 1.4).

    A_b = sum_{i in I_b} P_i A_i / P_b, with P_b = sum_{i in I_b} P_i,
    where I_b are the demand units (census sections) inside zone b.

    Returns (zones, A_b, P_b), with zones sorted as by `np.unique`. A zone
    with no population gets A_b = 0. Since sum_b P_b A_b = sum_i P_i A_i,
    conservation (section 1.3) also holds at zone level.
    """
    a = np.asarray(accessibility, dtype=np.float64)
    p = np.asarray(demand, dtype=np.float64)
    zone_of = np.asarray(zone_of)
    if not (a.shape == p.shape == zone_of.shape) or a.ndim != 1:
        raise ValueError("accessibility, demand and zone_of must be 1-D of the same length")
    if (p < 0).any():
        raise ValueError("demand must be non-negative")
    zones, index = np.unique(zone_of, return_inverse=True)
    zone_demand = np.bincount(index, weights=p, minlength=len(zones))
    weighted = np.bincount(index, weights=p * a, minlength=len(zones))
    zone_access = np.divide(
        weighted, zone_demand, out=np.zeros_like(weighted), where=zone_demand > 0
    )
    return zones, zone_access, zone_demand

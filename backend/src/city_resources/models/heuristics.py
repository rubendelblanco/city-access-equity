"""Heuristics to choose k of m candidate sites minimizing a set function.

Implements the methods of section 3.4 of docs/metodologia.md (equity
objective): greedy, swap local search (Teitz and Bart, 1968) and simulated
annealing (Kirkpatrick, Gelatt and Vecchi, 1983). They know nothing about the
objective: it is any function of the set of opened sites (an array of
distinct indices in 0..m-1), to be minimized. Every method returns exactly k
distinct sites.
"""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

type Objective = Callable[[NDArray[np.int64]], float]


@dataclass(frozen=True)
class HeuristicResult:
    opened: NDArray[np.int64]
    """Sites opened, ascending."""
    value: float
    """Objective at `opened`."""
    evaluations: int
    """Number of objective evaluations used."""


def greedy(objective: Objective, m: int, k: int) -> list[HeuristicResult]:
    """Open sites one at a time, each time the one giving the lowest objective
    (ties to the lowest index). Returns the solutions for 1..k sites, which
    are nested: the one for j sites contains the one for j - 1."""
    _check(m, k)
    opened: list[int] = []
    results: list[HeuristicResult] = []
    evaluations = 0
    for _ in range(k):
        best, best_value = -1, np.inf
        for c in range(m):
            if c in opened:
                continue
            value = objective(np.array([*opened, c], dtype=np.int64))
            evaluations += 1
            if value < best_value:
                best, best_value = c, value
        opened.append(best)
        results.append(HeuristicResult(np.sort(np.array(opened)), best_value, evaluations))
    return results


def swap_local_search(
    objective: Objective, m: int, start: NDArray[np.int64], *, tolerance: float = 1e-12
) -> HeuristicResult:
    """Swap (interchange) local search from `start` (Teitz and Bart, 1968).

    For each open site in turn, try replacing it by every closed candidate
    and make the best replacement if it lowers the objective by more than
    `tolerance`. Repeat full passes until none does: the result is a local
    optimum for single swaps.
    """
    opened = np.array(start, dtype=np.int64)
    _check(m, opened.size)
    if np.unique(opened).size != opened.size:
        raise ValueError("start must have distinct sites")
    value = objective(opened)
    evaluations = 1
    improved = True
    while improved:
        improved = False
        for position in range(opened.size):
            closed = np.setdiff1d(np.arange(m), opened)
            best, best_value = -1, value - tolerance
            trial = opened.copy()
            for c in closed:
                trial[position] = c
                trial_value = objective(trial)
                evaluations += 1
                if trial_value < best_value:
                    best, best_value = c, trial_value
            if best >= 0:
                opened[position] = best
                value = best_value
                improved = True
    return HeuristicResult(np.sort(opened), value, evaluations)


def simulated_annealing(
    objective: Objective,
    m: int,
    k: int,
    *,
    seed: int,
    steps: int = 20_000,
    t_start: float = 1e-3,
    t_end: float = 1e-6,
) -> HeuristicResult:
    """Simulated annealing over k-subsets from a random start.

    Each step proposes replacing a random open site by a random closed one.
    The move is accepted if it lowers the objective, and otherwise with
    probability exp(-increase / T). T decreases geometrically from `t_start`
    to `t_end` over `steps`. Returns the best solution seen.
    """
    _check(m, k)
    if k == m:
        opened = np.arange(m, dtype=np.int64)
        return HeuristicResult(opened, objective(opened), 1)
    if steps < 1 or not 0 < t_end <= t_start:
        raise ValueError("Expected steps >= 1 and 0 < t_end <= t_start")
    rng = np.random.default_rng(seed)
    current = rng.choice(m, k, replace=False).astype(np.int64)
    is_open = np.zeros(m, dtype=bool)
    is_open[current] = True
    value = objective(current)
    best, best_value = current.copy(), value
    cooling = (t_end / t_start) ** (1 / steps)
    temperature = t_start
    for _ in range(steps):
        position = rng.integers(k)
        c = int(rng.integers(m))
        while is_open[c]:
            c = int(rng.integers(m))
        trial = current.copy()
        trial[position] = c
        trial_value = objective(trial)
        increase = trial_value - value
        if increase <= 0 or rng.random() < np.exp(-increase / temperature):
            is_open[current[position]] = False
            is_open[c] = True
            current, value = trial, trial_value
            if value < best_value:
                best, best_value = current.copy(), value
        temperature *= cooling
    return HeuristicResult(np.sort(best), best_value, steps + 1)


def _check(m: int, k: int) -> None:
    if not 1 <= k <= m:
        raise ValueError(f"Expected 1 <= k <= m, got k={k}, m={m}")

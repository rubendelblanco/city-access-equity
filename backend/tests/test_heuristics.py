"""Equity objective and its heuristics (docs/metodologia.md, section 3.4)."""

from itertools import combinations, pairwise

import numpy as np
import pytest

from city_resources.models.accessibility import (
    ExpansionThreeStepFCA,
    binary_decay,
    gaussian_decay,
    three_step_fca,
)
from city_resources.models.heuristics import greedy, simulated_annealing, swap_local_search
from city_resources.models.inequality import weighted_gini


def _instance(seed: int, n: int = 30, m: int = 4, c: int = 8):
    rng = np.random.default_rng(seed)
    units = rng.uniform(0, 3000, (n, 2))
    facilities = rng.uniform(0, 3000, (m, 2))
    sites = rng.uniform(0, 3000, (c, 2))
    population = rng.integers(0, 500, n).astype(float)
    supply = rng.integers(1, 20, m).astype(float)
    d = np.linalg.norm(units[:, None] - facilities[None], axis=2)
    dc = np.linalg.norm(units[:, None] - sites[None], axis=2)
    return population, supply, d, dc


@pytest.mark.parametrize("decay", [binary_decay, gaussian_decay])
@pytest.mark.parametrize("opened", [[], [3], [0, 5, 7]])
def test_expansion_matches_the_reference_3sfca(decay, opened) -> None:
    p, s, d, dc = _instance(0)
    d[0] = np.inf  # a unit that reaches no existing facility
    fast = ExpansionThreeStepFCA(p, s, d, dc, 12.0, 1000.0, decay)
    reference = three_step_fca(
        p, np.r_[s, np.full(len(opened), 12.0)], np.hstack([d, dc[:, opened]]), 1000.0, decay
    )
    np.testing.assert_allclose(fast.accessibility(opened), reference.accessibility, atol=1e-15)


def test_expansion_rejects_bad_input() -> None:
    p, s, d, dc = _instance(0)
    fast = ExpansionThreeStepFCA(p, s, d, dc, 12.0, 1000.0)
    with pytest.raises(ValueError, match="distinct"):
        fast.accessibility([1, 1])
    with pytest.raises(ValueError, match="distinct"):
        fast.accessibility([8])
    with pytest.raises(ValueError, match="rows"):
        ExpansionThreeStepFCA(p, s, d, dc[:3], 12.0, 1000.0)


def _gini_objective(seed: int):
    p, s, d, dc = _instance(seed)
    fast = ExpansionThreeStepFCA(p, s, d, dc, 12.0, 1000.0)
    return (lambda opened: weighted_gini(fast.accessibility(opened), p)), dc.shape[1]


def _brute_force(objective, m: int, k: int) -> float:
    return min(objective(np.array(s)) for s in combinations(range(m), k))


@pytest.mark.parametrize("seed", range(4))
def test_greedy_is_exact_for_one_site_and_nested(seed) -> None:
    objective, m = _gini_objective(seed)
    results = greedy(objective, m, 3)
    assert results[0].value == pytest.approx(_brute_force(objective, m, 1))
    for smaller, larger in pairwise(results):
        assert set(smaller.opened) < set(larger.opened)
    assert [len(r.opened) for r in results] == [1, 2, 3]


@pytest.mark.parametrize("seed", range(4))
@pytest.mark.parametrize("k", [2, 3])
def test_local_search_improves_greedy_to_a_local_optimum(seed, k) -> None:
    objective, m = _gini_objective(seed)
    start = greedy(objective, m, k)[-1]
    result = swap_local_search(objective, m, start.opened)
    assert result.value <= start.value + 1e-12
    assert result.value == pytest.approx(objective(result.opened))
    assert result.value >= _brute_force(objective, m, k) - 1e-12
    # No single swap improves it.
    for position in range(k):
        for c in set(range(m)) - set(result.opened):
            trial = result.opened.copy()
            trial[position] = c
            assert objective(trial) >= result.value - 1e-12


@pytest.mark.parametrize("seed", range(4))
def test_annealing_finds_the_optimum_of_small_instances(seed) -> None:
    objective, m = _gini_objective(seed)
    # Gini changes between neighbouring solutions are ~0.01 here, so the
    # temperature starts around that size.
    result = simulated_annealing(objective, m, 3, seed=seed, steps=2000, t_start=0.05, t_end=1e-5)
    assert result.value == pytest.approx(_brute_force(objective, m, 3))
    assert len(set(result.opened)) == 3
    assert result.value == pytest.approx(objective(result.opened))


def test_annealing_is_reproducible() -> None:
    objective, m = _gini_objective(1)
    first = simulated_annealing(objective, m, 2, seed=7, steps=300)
    second = simulated_annealing(objective, m, 2, seed=7, steps=300)
    assert first.opened.tolist() == second.opened.tolist()


def test_heuristics_reject_bad_input() -> None:
    objective, m = _gini_objective(0)
    with pytest.raises(ValueError, match="k <= m"):
        greedy(objective, m, 0)
    with pytest.raises(ValueError, match="k <= m"):
        simulated_annealing(objective, m, m + 1, seed=0)
    with pytest.raises(ValueError, match="distinct"):
        swap_local_search(objective, m, np.array([1, 1]))

"""Location models with the existing network fixed (docs/metodologia.md, sections 3.1-3.3)."""

from itertools import combinations

import numpy as np
import pytest

from city_resources.models.location import (
    coverage_gain,
    distance_gain,
    greedy_max_coverage,
    greedy_p_median,
    max_coverage,
    p_median,
)


def _line():
    # Units at x = 0, 10, 20, 30; the existing facility is at x = 0.
    # Candidates at x = 10, 20, 30.
    units = np.array([0.0, 10.0, 20.0, 30.0])
    population = np.array([5.0, 1.0, 2.0, 4.0])
    current = units.copy()
    candidates = np.abs(units[:, None] - np.array([10.0, 20.0, 30.0])[None, :])
    return population, current, candidates


def test_max_coverage_on_a_line():
    p, big_d, d = _line()
    # d0 = 5: only the unit at the candidate itself gets covered.
    result = max_coverage(p, big_d, d, 1, 5)
    assert result.opened.tolist() == [2]
    assert result.gain == 4.0
    # d0 = 10: a site at x = 20 covers x = 10, 20, 30 (all uncovered but x = 10).
    result = max_coverage(p, big_d, d, 1, 10)
    assert result.opened.tolist() == [1]
    assert result.gain == 6.0


def test_p_median_on_a_line():
    p, big_d, d = _line()
    result = p_median(p, big_d, d, 1)
    # Site at x = 30 saves 2*10 + 4*30 = 140; at x = 20: 1*0 + 2*20 + 4*20 = 120.
    assert result.opened.tolist() == [2]
    assert result.gain == 140.0
    result = p_median(p, big_d, d, 2)
    assert result.opened.tolist() == [1, 2]
    assert result.gain == distance_gain(p, big_d, d, [1, 2]) == 2 * 20 + 4 * 30


def test_stops_when_nothing_else_helps():
    p, big_d, d = _line()
    # Only x = 20 and x = 30 lack cover within 10, and the site at x = 20
    # covers both: further sites add nothing and are not opened.
    for solve in (max_coverage, greedy_max_coverage):
        result = solve(p, big_d, d, 3, 10)
        assert result.gain == 6.0
        assert result.opened.tolist() == [1]
    for solve in (p_median, greedy_p_median):
        result = solve(p, big_d, d, 3)
        assert result.gain == distance_gain(p, big_d, d, [0, 1, 2])
        assert len(result.opened) == 3


def _random_instance(seed: int, n: int = 25, m: int = 7):
    rng = np.random.default_rng(seed)
    units = rng.uniform(0, 100, (n, 2))
    sites = rng.uniform(0, 100, (m, 2))
    existing = rng.uniform(0, 100, (2, 2))
    population = rng.integers(0, 50, n).astype(float)
    current = np.linalg.norm(units[:, None] - existing[None], axis=2).min(axis=1)
    candidates = np.linalg.norm(units[:, None] - sites[None], axis=2)
    return population, current, candidates


@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize("k", [1, 2, 3])
def test_exact_matches_brute_force_and_beats_greedy(seed, k):
    p, big_d, d = _random_instance(seed)
    m = d.shape[1]
    d0 = 25.0
    best_cover = max(coverage_gain(p, big_d, d, s, d0) for s in combinations(range(m), k))
    best_distance = max(distance_gain(p, big_d, d, s) for s in combinations(range(m), k))

    exact = max_coverage(p, big_d, d, k, d0)
    assert exact.gain == pytest.approx(best_cover)
    exact_pm = p_median(p, big_d, d, k)
    assert exact_pm.gain == pytest.approx(best_distance)

    # Greedy: never better than the optimum, and within the 1 - 1/e guarantee.
    bound = 1 - 1 / np.e
    greedy = greedy_max_coverage(p, big_d, d, k, d0)
    assert bound * best_cover - 1e-9 <= greedy.gain <= best_cover + 1e-9
    greedy_pm = greedy_p_median(p, big_d, d, k)
    assert bound * best_distance - 1e-9 <= greedy_pm.gain <= best_distance + 1e-9


def test_greedy_is_nested():
    p, big_d, d = _random_instance(1, m=10)
    three = greedy_p_median(p, big_d, d, 3).opened
    two = greedy_p_median(p, big_d, d, 2).opened
    assert three[:2].tolist() == two.tolist()


def test_unreachable_candidates_are_ignored():
    p, big_d, d = _line()
    d[:, 2] = np.inf
    assert 2 not in p_median(p, big_d, d, 1).opened
    assert 2 not in max_coverage(p, big_d, d, 1, 10).opened


def test_rejects_bad_input():
    p, big_d, d = _line()
    with pytest.raises(ValueError, match="k must"):
        max_coverage(p, big_d, d, 0, 10)
    with pytest.raises(ValueError, match="existing facility"):
        p_median(p, np.array([0.0, np.inf, 1.0, 1.0]), d, 1)
    with pytest.raises(ValueError, match="Expected"):
        p_median(p, big_d, d[:2], 1)

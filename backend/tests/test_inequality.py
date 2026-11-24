"""Income-related inequality measures (docs/metodologia.md, section 2.3)."""

import numpy as np
import pytest

from city_resources.models.inequality import (
    concentration_index,
    fractional_rank,
    group_mean_ratio,
    quantile_means,
    weighted_gini,
)


def test_fractional_rank_hand_example():
    # P = 4: the first unit covers [0, 0.25], the second [0.25, 0.5], the third [0.5, 1].
    rank = fractional_rank([3.0, 1.0, 2.0], [2.0, 1.0, 1.0])
    np.testing.assert_allclose(rank, [0.75, 0.125, 0.375])


def test_fractional_rank_ties_share_their_midpoint():
    rank = fractional_rank([1.0, 1.0, 2.0], [1.0, 1.0, 2.0])
    np.testing.assert_allclose(rank, [0.25, 0.25, 0.75])


def test_fractional_rank_weighted_mean_is_one_half():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 20, size=200).astype(float)  # many ties
    p = rng.uniform(0, 5, size=200)
    assert np.average(fractional_rank(y, p), weights=p) == pytest.approx(0.5)


def test_concentration_index_hand_example():
    # Only the richest half has access: mean 0.5, and the concentration curve
    # stays at 0 until half the population, so C = 1 - 2 * 0.25 = 0.5.
    assert concentration_index([0.0, 0.0, 1.0], [1.0, 2.0, 3.0], [1.0, 1.0, 2.0]) == pytest.approx(
        0.5
    )


def test_concentration_index_changes_sign_when_the_ranking_is_reversed():
    rng = np.random.default_rng(1)
    a, y, p = rng.uniform(0, 10, 50), rng.uniform(0, 1, 50), rng.uniform(1, 3, 50)
    assert concentration_index(a, -y, p) == pytest.approx(-concentration_index(a, y, p))


def test_concentration_index_is_zero_for_equal_values_and_scale_free():
    y, p = [1.0, 2.0, 3.0, 4.0], [1.0, 2.0, 1.0, 3.0]
    assert concentration_index([5.0, 5.0, 5.0, 5.0], y, p) == pytest.approx(0.0)
    a = [1.0, 4.0, 2.0, 8.0]
    assert concentration_index(np.multiply(a, 7), y, p) == pytest.approx(
        concentration_index(a, y, p)
    )


def test_concentration_index_ranked_by_itself_is_the_gini():
    rng = np.random.default_rng(2)
    a, p = rng.uniform(0, 10, 80), rng.uniform(1, 3, 80)
    a[:10] = 0.0  # ties at zero access
    gini = weighted_gini(a, p)
    assert concentration_index(a, a, p) == pytest.approx(gini)
    # Any other ranking gives a smaller absolute value.
    assert abs(concentration_index(a, rng.uniform(size=80), p)) <= gini


def test_concentration_index_is_nan_without_access():
    assert np.isnan(concentration_index([0.0, 0.0], [1.0, 2.0], [1.0, 1.0]))


def test_quantile_means_one_unit_per_quintile():
    means = quantile_means([50.0, 10.0, 30.0, 20.0, 40.0], [5.0, 1.0, 3.0, 2.0, 4.0], [1.0] * 5)
    np.testing.assert_allclose(means, [10.0, 20.0, 30.0, 40.0, 50.0])


def test_quantile_means_weights_and_empty_groups():
    # Ranks 0.25 and 0.75: groups 2 and 4 of 5; the rest are empty.
    means = quantile_means([1.0, 3.0], [1.0, 2.0], [1.0, 1.0])
    np.testing.assert_allclose(means, [np.nan, 1.0, np.nan, 3.0, np.nan])
    # Two units in the bottom half, weighted 1 and 3.
    means = quantile_means([0.0, 4.0, 10.0], [1.0, 1.0, 2.0], [1.0, 3.0, 4.0], n_groups=2)
    np.testing.assert_allclose(means, [3.0, 10.0])


def test_rejects_missing_values():
    with pytest.raises(ValueError):
        concentration_index([1.0, np.nan], [1.0, 2.0], [1.0, 1.0])


def test_group_mean_ratio_hand_example():
    # Overall mean (10*2 + 10*4) / 20 = 3; the group (1 and 4 people) has
    # (1*2 + 4*4) / 5 = 3.6, so the ratio is 1.2.
    assert group_mean_ratio([2.0, 4.0], [1.0, 4.0], [10.0, 10.0]) == pytest.approx(1.2)


def test_group_mean_ratio_is_one_for_a_proportional_group():
    rng = np.random.default_rng(3)
    a, p = rng.uniform(0, 10, 30), rng.uniform(1, 100, 30)
    assert group_mean_ratio(a, 0.2 * p, p) == pytest.approx(1.0)


def test_group_mean_ratio_edge_cases():
    assert np.isnan(group_mean_ratio([1.0, 2.0], [0.0, 0.0], [1.0, 1.0]))
    assert np.isnan(group_mean_ratio([0.0, 0.0], [1.0, 1.0], [1.0, 1.0]))
    with pytest.raises(ValueError):
        group_mean_ratio([1.0, 2.0], [2.0, 0.0], [1.0, 1.0])  # group larger than the unit

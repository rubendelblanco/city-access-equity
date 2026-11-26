"""Income-related inequality measures (docs/metodologia.md, section 2.3)."""

import numpy as np
import pytest
from scipy.stats import spearmanr

from city_resources.models.inequality import (
    bootstrap_p_value,
    cluster_bootstrap,
    concentration_index,
    fractional_rank,
    group_mean_ratio,
    income_statistics,
    percentile_interval,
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


def test_income_statistics_match_the_scalar_measures():
    rng = np.random.default_rng(3)
    n = 200
    # Rounded income, so that there are ties as in the INE data.
    income = np.round(rng.lognormal(10, 0.4, n), -3)
    population = rng.integers(500, 2500, n).astype(float)
    values = np.column_stack(
        [rng.gamma(2, 3, n), -0.001 * income + rng.normal(0, 1, n) + 50, np.zeros(n)]
    )
    stats = income_statistics(values, income, population)
    for k in range(2):
        assert stats.concentration[k] == pytest.approx(
            concentration_index(values[:, k], income, population)
        )
        means = quantile_means(values[:, k], income, population)
        assert stats.quantile_ratio[k] == pytest.approx(means[0] / means[-1])
        assert stats.spearman[k] == pytest.approx(spearmanr(values[:, k], income).statistic)
    # A column that is all zeros has no defined index, ratio or correlation.
    assert np.isnan(stats.concentration[2])
    assert np.isnan(stats.quantile_ratio[2])
    assert np.isnan(stats.spearman[2])


def test_income_statistics_reject_bad_shapes():
    with pytest.raises(ValueError, match="one row per unit"):
        income_statistics(np.ones((3, 2)), [1, 2], [1, 1])


def test_cluster_bootstrap_draws_whole_clusters():
    clusters = np.array(["b", "a", "b", "c", "a", "b"])
    for sample in cluster_bootstrap(clusters, 50, np.random.default_rng(0)):
        drawn = clusters[sample]
        # Every drawn cluster comes with all its units.
        for c, count in zip(*np.unique(drawn, return_counts=True), strict=True):
            assert count % (clusters == c).sum() == 0
        # As many clusters as there are.
        assert (
            sum(
                count // (clusters == c).sum()
                for c, count in zip(*np.unique(drawn, return_counts=True), strict=True)
            )
            == 3
        )


def test_cluster_bootstrap_is_reproducible():
    clusters = np.repeat(np.arange(10), 3)
    first = list(cluster_bootstrap(clusters, 5, np.random.default_rng(7)))
    second = list(cluster_bootstrap(clusters, 5, np.random.default_rng(7)))
    assert all(np.array_equal(a, b) for a, b in zip(first, second, strict=True))


def test_percentile_interval_and_p_value():
    draws = np.arange(1, 1001, dtype=float)[:, None] / 1000 - 0.1
    lower, upper = percentile_interval(draws, 0.9)[:, 0]
    assert lower == pytest.approx(np.quantile(draws, 0.05))
    assert upper == pytest.approx(np.quantile(draws, 0.95))
    # 100 of the 1000 draws are <= 0: p = 2 * 100 / 1000.
    assert bootstrap_p_value(draws, 0.0)[0] == pytest.approx(0.2)
    assert bootstrap_p_value(draws, -1.0)[0] == 0
    assert bootstrap_p_value(np.zeros((10, 1)), 0.0)[0] == 1


def test_cluster_bootstrap_interval_covers_a_clear_relation():
    # Access falls with income within and across clusters: the interval of C
    # lies below 0 and the p-value is small.
    rng = np.random.default_rng(5)
    clusters = np.repeat(np.arange(60), 20)
    income = rng.normal(0, 1, 60)[clusters] + rng.normal(0, 0.3, clusters.size)
    access = np.exp(-0.5 * income + rng.normal(0, 0.2, clusters.size))
    population = np.ones(clusters.size)
    draws = np.array(
        [
            income_statistics(access[i], income[i], population[i]).concentration
            for i in cluster_bootstrap(clusters, 300, rng)
        ]
    )
    assert percentile_interval(draws)[1, 0] < 0
    assert bootstrap_p_value(draws, 0.0)[0] < 0.01

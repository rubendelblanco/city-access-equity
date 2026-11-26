import numpy as np
import pytest

from city_resources.models.accessibility import (
    aggregate_to_zones,
    binary_decay,
    gaussian_decay,
    three_step_fca,
    two_step_fca,
)
from city_resources.models.inequality import weighted_gini

RNG = np.random.default_rng(42)


def test_two_step_fca_hand_example() -> None:
    # Zone 0 reaches both facilities, zone 1 only facility 1.
    demand = [100, 300]
    supply = [1, 2]
    d = np.array([[500, 800], [np.inf, 400]])
    result = two_step_fca(demand, supply, d, d0=1000)
    # R_0 = 1/100, R_1 = 2/(100 + 300)
    np.testing.assert_allclose(result.supply_ratio, [0.01, 0.005])
    # A_0 = R_0 + R_1, A_1 = R_1
    np.testing.assert_allclose(result.accessibility, [0.015, 0.005])


@pytest.mark.parametrize("decay", [binary_decay, gaussian_decay])
def test_supply_is_conserved(decay) -> None:
    # Section 1.3: sum_i P_i A_i = sum_j S_j when every facility has demand in reach.
    n, m = 50, 12
    demand = RNG.integers(100, 10_000, n)
    supply = RNG.uniform(0.5, 3, m)
    d = RNG.uniform(0, 3000, (n, m))
    d[0, :] = 10  # guarantee every facility reaches at least one zone
    result = two_step_fca(demand, supply, d, d0=1500, decay=decay)
    assert np.dot(demand, result.accessibility) == pytest.approx(supply.sum())


def test_facility_without_demand_in_reach_is_ignored() -> None:
    result = two_step_fca([100], [1, 1], [[100, 5000]], d0=1000)
    np.testing.assert_allclose(result.supply_ratio, [0.01, 0.0])
    np.testing.assert_allclose(result.accessibility, [0.01])


def test_zone_without_facility_in_reach_has_zero_access() -> None:
    result = two_step_fca([100, 100], [1], [[100], [5000]], d0=1000)
    assert result.accessibility[1] == 0


def test_gaussian_decay_bounds() -> None:
    d = np.array([0.0, 500.0, 1000.0, 1500.0])
    w = gaussian_decay(d, 1000)
    assert w[0] == pytest.approx(1)
    assert 0 < w[1] < 1
    assert w[2] == pytest.approx(0)
    assert w[3] == 0


def test_rejects_wrong_shapes() -> None:
    with pytest.raises(ValueError):
        two_step_fca([1, 2], [1], [[1, 2]], d0=1)


def test_gini_equal_values_is_zero() -> None:
    assert weighted_gini([3, 3, 3], [10, 20, 30]) == pytest.approx(0)


def test_gini_all_to_one() -> None:
    # Two equal groups, one gets everything: G = 1/2.
    assert weighted_gini([0, 1], [1, 1]) == pytest.approx(0.5)


def test_gini_weights_match_repeated_observations() -> None:
    weighted = weighted_gini([1, 4], [2, 1])
    repeated = weighted_gini([1, 1, 4], [1, 1, 1])
    assert weighted == pytest.approx(repeated)


def test_gini_matches_the_pairwise_definition() -> None:
    # Section 2.1 by its double sum, with ties and zero weights.
    a = RNG.integers(0, 6, 40).astype(float)
    p = RNG.integers(0, 10, 40).astype(float)
    pairwise = (p[:, None] * p[None, :] * np.abs(a[:, None] - a[None, :])).sum() / (
        2 * p.sum() ** 2 * (p @ a / p.sum())
    )
    assert weighted_gini(a, p) == pytest.approx(pairwise)


def test_aggregate_to_zones_hand_example() -> None:
    # Section 1.4: zone "a" has two sections, zone "b" one.
    zones, access, population = aggregate_to_zones(
        accessibility=[0.0, 0.03, 0.01], demand=[100, 300, 50], zone_of=["a", "a", "b"]
    )
    assert list(zones) == ["a", "b"]
    # A_a = (100 * 0 + 300 * 0.03) / 400
    np.testing.assert_allclose(access, [0.0225, 0.01])
    np.testing.assert_allclose(population, [400, 50])


def test_aggregation_preserves_conservation() -> None:
    # sum_b P_b A_b = sum_i P_i A_i = sum_j S_j
    n, m = 60, 8
    demand = RNG.integers(100, 3000, n)
    supply = RNG.uniform(0.5, 3, m)
    d = RNG.uniform(0, 3000, (n, m))
    d[0, :] = 10
    sections = two_step_fca(demand, supply, d, d0=1500, decay=gaussian_decay)
    _, access, population = aggregate_to_zones(
        sections.accessibility, demand, RNG.integers(0, 7, n)
    )
    assert np.dot(population, access) == pytest.approx(supply.sum())


def test_zone_without_population_gets_zero() -> None:
    _, access, _ = aggregate_to_zones([0.5, 0.2], [0, 10], ["empty", "full"])
    np.testing.assert_allclose(access, [0.0, 0.2])


def test_three_step_fca_hand_example() -> None:
    # Same layout as the 2SFCA example: zone 0 reaches both facilities, zone 1
    # only facility 1. Binary decay, so zone 0 splits half and half.
    demand = [100, 300]
    supply = [2, 4]
    d = np.array([[500, 800], [np.inf, 400]])
    result = three_step_fca(demand, supply, d, d0=1000, decay=binary_decay)
    # D_0 = 0.5 * 100 = 50, D_1 = 0.5 * 100 + 300 = 350
    np.testing.assert_allclose(result.catchment_demand, [50, 350])
    np.testing.assert_allclose(result.supply_ratio, [2 / 50, 4 / 350])
    # A_0 = 0.5 R_0 + 0.5 R_1, A_1 = R_1
    np.testing.assert_allclose(result.accessibility, [0.02 + 2 / 350, 4 / 350])


@pytest.mark.parametrize("decay", [binary_decay, gaussian_decay])
def test_three_step_fca_conserves_supply(decay) -> None:
    # Section 1.7: sum_i P_i A_i = sum_j S_j, as in the 2SFCA.
    n, m = 50, 12
    demand = RNG.integers(100, 10_000, n)
    supply = RNG.uniform(0.5, 3, m)
    d = RNG.uniform(0, 3000, (n, m))
    d[0, :] = 10
    result = three_step_fca(demand, supply, d, d0=1500, decay=decay)
    assert np.dot(demand, result.accessibility) == pytest.approx(supply.sum())


def test_three_step_fca_splits_instead_of_multiplying() -> None:
    # One zone with five identical facilities in reach: each sees a fifth of it.
    result = three_step_fca([1000], [1] * 5, [[300] * 5], d0=1000, decay=binary_decay)
    np.testing.assert_allclose(result.catchment_demand, [200] * 5)
    classic = two_step_fca([1000], [1] * 5, [[300] * 5], d0=1000, decay=binary_decay)
    np.testing.assert_allclose(classic.catchment_demand, [1000] * 5)


def test_three_step_fca_equals_two_step_without_overlap() -> None:
    # If every zone reaches a single facility, G is 0 or 1 and nothing is shared.
    d = np.array([[200, 5000], [700, 5000], [5000, 300]])
    for decay in (binary_decay, gaussian_decay):
        three = three_step_fca([100, 200, 300], [2, 3], d, d0=1000, decay=decay)
        two = two_step_fca([100, 200, 300], [2, 3], d, d0=1000, decay=decay)
        np.testing.assert_allclose(three.accessibility, two.accessibility)


def test_three_step_fca_keeps_zero_access() -> None:
    result = three_step_fca([100, 100], [1], [[100], [5000]], d0=1000)
    assert result.accessibility[1] == 0

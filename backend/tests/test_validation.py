import numpy as np
import pytest

from city_resources.models.accessibility import binary_decay, two_step_fca
from city_resources.models.validation import compare_with_reference, nearest_allocation


def test_catchment_demand_is_the_step_one_denominator() -> None:
    # Zone 0 reaches both facilities, zone 1 only the second one.
    d = np.array([[500.0, 800.0], [5000.0, 900.0]])
    res = two_step_fca([100, 300], [2, 4], d, d0=1000, decay=binary_decay)
    np.testing.assert_allclose(res.catchment_demand, [100, 400])
    np.testing.assert_allclose(res.supply_ratio, [2 / 100, 4 / 400])


def test_nearest_allocation_partitions_the_demand() -> None:
    d = np.array([[100.0, 900.0], [800.0, 200.0], [300.0, 400.0], [np.inf, np.inf]])
    allocated = nearest_allocation([10, 20, 30, 40], d)
    np.testing.assert_allclose(allocated, [40, 20])  # the unreachable zone is left out


def test_proportional_model_is_a_perfect_match() -> None:
    # Overlapping catchments double every value: same shape, no error.
    reference = np.array([1000.0, 2500.0, 4000.0, 1500.0])
    result = compare_with_reference(2 * reference, reference)
    assert result.spearman == pytest.approx(1.0)
    assert result.median_abs_log_ratio == pytest.approx(0.0)
    assert result.n == 4


def test_typical_relative_error_hand_example() -> None:
    # Same totals; ratios 1.25, 0.8, 1.25, 0.8 -> |log| = ln 1.25 for all.
    result = compare_with_reference([125, 100, 250, 200], [100, 125, 200, 250])
    assert result.median_abs_log_ratio == pytest.approx(np.log(1.25))
    assert result.typical_relative_error == pytest.approx(0.25)


def test_facilities_without_reference_are_left_out() -> None:
    result = compare_with_reference([1, 2, 3, 99], [10, 20, 30, np.nan])
    assert result.n == 3
    assert result.spearman == pytest.approx(1.0)

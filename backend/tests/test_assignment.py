import numpy as np
import pytest

from city_resources.models.assignment import link_groups, pooled_accessibility


def test_link_groups_merges_shared_zones_and_facilities() -> None:
    # Zone 0 <- facility 0; zone 1 <- facilities 1 and 2; zone 2 <- facility 2;
    # zone 3 has no link.
    zone_group, facility_group = link_groups(4, 3, [0, 1, 1, 2], [0, 1, 2, 2])
    assert zone_group[1] == zone_group[2] == facility_group[1] == facility_group[2]
    assert zone_group[0] == facility_group[0] != zone_group[1]
    assert zone_group[3] not in set(facility_group)


def test_pooled_accessibility_hand_example() -> None:
    # Group 0: 100 + 300 people, 2 doctors. Group 1: 200 people, 4 doctors.
    a = pooled_accessibility([100, 300, 200], [2, 4], [0, 0, 1], [0, 1])
    np.testing.assert_allclose(a, [2 / 400, 2 / 400, 4 / 200])


def test_pooled_accessibility_conserves_supply() -> None:
    rng = np.random.default_rng(3)
    demand = rng.integers(100, 5000, 40)
    supply = rng.uniform(1, 20, 6)
    unit_group = rng.integers(0, 6, 40)
    unit_group[:6] = np.arange(6)  # every group has demand
    a = pooled_accessibility(demand, supply, unit_group, np.arange(6))
    assert np.dot(demand, a) == pytest.approx(supply.sum())


def test_group_without_demand_gets_zero() -> None:
    a = pooled_accessibility([100], [1, 5], [0], [0, 1])
    np.testing.assert_allclose(a, [0.01])

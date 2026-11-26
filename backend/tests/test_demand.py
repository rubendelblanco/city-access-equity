"""Age-weighted demand (section 1.10 of docs/metodologia.md, D27)."""

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
from shapely.geometry import Point

from city_resources.models.demand import (
    demand_weights,
    estimate_visit_rates,
    pooled_weight,
    weighted_demand,
)
from city_resources.pipeline import _age_weighted_demand
from city_resources.sources.madrid import _load_assigned_population, _read_observatory_counts


def test_visit_rates_recover_exact_rates():
    rng = np.random.default_rng(0)
    children, adults, older = (rng.integers(1_000, 20_000, 30) for _ in range(3))
    rates = estimate_visit_rates(
        children, adults, older, 4.5 * children, 3.0 * adults + 7.0 * older
    )
    assert rates.children == pytest.approx(4.5)
    assert rates.adults == pytest.approx(3.0)
    assert rates.older == pytest.approx(7.0)
    assert rates.r_squared == pytest.approx(1.0)
    assert rates.facilities == 30


def test_visit_rates_are_non_negative():
    # Visits fall with the adults: least squares would give them a negative rate.
    adults, older = np.array([1.0, 2.0, 3.0]), np.array([1.0, 1.0, 1.0])
    rates = estimate_visit_rates([1, 1, 1], adults, older, [1, 1, 1], [10.0, 9.0, 8.0])
    assert rates.adults == 0
    assert rates.older > 0


def test_visit_rates_reject_bad_input():
    with pytest.raises(ValueError, match="1-D"):
        estimate_visit_rates([1, 2], [1, 2], [1], [1, 2], [1, 2])
    with pytest.raises(ValueError, match="non-negative"):
        estimate_visit_rates([1, 2], [1, -2], [1, 2], [1, 2], [1, 2])


def test_weights_keep_the_total_demand():
    rates, groups = [4.5, 3.0, 7.0], np.array([100.0, 600.0, 300.0])
    w = demand_weights(rates, groups)
    assert w @ groups == pytest.approx(groups.sum())
    # Relative visit rates are kept.
    assert w[2] / w[1] == pytest.approx(7.0 / 3.0)
    units = np.array([[10, 60, 30], [0, 100, 0]])
    assert weighted_demand(units, w).tolist() == pytest.approx(
        [100.0 * (w @ [0.1, 0.6, 0.3]), w[1] * 100]
    )


def test_pooled_weight_is_a_weighted_mean():
    assert pooled_weight([1.2, 0.8], [3, 1]) == pytest.approx(1.1)
    with pytest.raises(ValueError):
        pooled_weight([1.0], [0])


def _ages(rows: dict[str, dict[int, int]]) -> pd.DataFrame:
    return pd.DataFrame(
        [(s, age, n) for s, counts in rows.items() for age, n in counts.items()],
        columns=["section_id", "age", "population"],
    )


def test_age_weighted_demand_keeps_city_population_and_weights_neighbours():
    # Two city sections: one young, one old. One neighbouring section.
    ages = _ages({"a": {5: 20, 15: 10, 30: 60, 70: 10}, "b": {40: 50, 80: 50}})
    demand = gpd.GeoDataFrame(
        {
            "section_id": ["a", "b", "n"],
            "population": [100, 100, 200],
            "share_under_18": [np.nan, np.nan, 0.25],
            "share_65_plus": [np.nan, np.nan, 0.25],
            "in_city": [True, True, False],
        },
        geometry=[Point(0, 0)] * 3,
    )
    supply = pd.DataFrame(
        {
            "assigned_children": [20.0, np.nan],
            "assigned_adults": [70.0, np.nan],
            "assigned_older": [60.0, np.nan],
        }
    )
    rng = np.random.default_rng(1)
    children, adults, older = (rng.integers(1_000, 20_000, 10) for _ in range(3))
    activity = pd.DataFrame(
        {
            "children": children,
            "adults": adults,
            "older": older,
            "paediatric_visits": 4.0 * children,
            "family_visits": 3.0 * adults + 6.0 * older,
        }
    )
    demand, supply, summary = _age_weighted_demand(ages, activity, demand, supply)

    weighted = demand["weighted_population"].to_numpy()
    assert weighted[:2].sum() == pytest.approx(200)
    # City groups: 20 children, 120 adults, 60 older -> mean rate 4.0.
    w = np.array([4.0, 3.0, 6.0]) / 4.0
    assert weighted[:2] == pytest.approx([20 * w[0] + 70 * w[1] + 10 * w[2], 50 * w[1] + 50 * w[2]])
    # Under-18s pool 20 children and 10 teenagers.
    under_18 = (20 * w[0] + 10 * w[1]) / 30
    assert summary["under_18_weight"] == pytest.approx(under_18, abs=1e-4)
    assert weighted[2] == pytest.approx(200 * (0.25 * under_18 + 0.5 * w[1] + 0.25 * w[2]))
    assigned = supply["assigned_weighted"].to_numpy()
    assert assigned[0] == pytest.approx(20 * w[0] + 70 * w[1] + 60 * w[2])
    assert np.isnan(assigned[1])
    assert summary["groups"]["older"]["weight"] == pytest.approx(w[2])


OBSERVATORY_HEADER = "Apartado;Indicador;Centro de Salud;Resultado 2025;C Madrid 2025\n"
BANDS = {
    "Población asignada 0-2 años": 100,
    "Población asignada 3-6 años": 200,
    "Población asignada 7-13 años": 300,
    "Población asignada 14-64 años": 4000,
    "Población asignada igual o mayor de 65 años": 1500,
}


def _observatory(tmp_path, rows: list[tuple[str, str, str]]):
    path = tmp_path / "primary_care_results.csv"
    lines = [f"Datos generales;{ind};{centre};{value};1\n" for centre, ind, value in rows]
    # Another section and a percentage: ignored.
    lines.append("Calidad;Otro;C.S. Uno;77,23%;1\n")
    path.write_bytes((OBSERVATORY_HEADER + "".join(lines)).encode("cp1252"))
    return path


def test_assigned_population_by_group(tmp_path):
    rows = [("C.S. Uno", band, f"{n:,}".replace(",", ".")) for band, n in BANDS.items()]
    assigned = _load_assigned_population(_observatory(tmp_path, rows))
    row = assigned.iloc[0]
    assert row["assigned_population"] == 6100
    assert (row["assigned_children"], row["assigned_adults"], row["assigned_older"]) == (
        600,
        4000,
        1500,
    )


def test_observatory_counts_leave_missing_values_as_nan(tmp_path):
    visits = "Número de consultas totales en el año Pediatría"
    rows = [("C.S. Uno", visits, "12.345"), ("C.S. Dos", "Población asignada 0-2 años", "5")]
    counts = _read_observatory_counts(
        _observatory(tmp_path, rows), [visits, "Población asignada 0-2 años"]
    )
    assert counts.loc["C.S. Uno", visits] == 12345
    assert np.isnan(counts.loc["C.S. Dos", visits])


def test_observatory_counts_reject_decimals(tmp_path):
    rows = [("C.S. Uno", "Población asignada 0-2 años", "5,5")]
    with pytest.raises(ValueError, match="number format"):
        _read_observatory_counts(_observatory(tmp_path, rows), ["Población asignada 0-2 años"])

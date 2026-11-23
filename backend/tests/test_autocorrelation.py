import geopandas as gpd
import numpy as np
import pytest
from scipy.sparse import csr_array
from shapely.geometry import box

from city_resources.models.autocorrelation import (
    HIGH_HIGH,
    LOW_LOW,
    NOT_SIGNIFICANT,
    local_moran,
    max_influence,
    moran,
    row_standardize,
)
from city_resources.spatial_weights import queen_contiguity


def _rng() -> np.random.Generator:
    return np.random.default_rng(7)


def _line(n: int) -> csr_array:
    """Zones on a line, each one neighbour of the next."""
    c = np.zeros((n, n))
    for i in range(n - 1):
        c[i, i + 1] = c[i + 1, i] = 1
    return row_standardize(csr_array(c))


def _grid(rows: int, cols: int, *, queen: bool) -> csr_array:
    """Square cells numbered row by row; rook or queen contiguity."""
    n = rows * cols
    c = np.zeros((n, n))
    for r in range(rows):
        for q in range(cols):
            for dr in (-1, 0, 1):
                for dq in (-1, 0, 1):
                    if (dr, dq) == (0, 0) or (not queen and dr and dq):
                        continue
                    rr, qq = r + dr, q + dq
                    if 0 <= rr < rows and 0 <= qq < cols:
                        c[r * cols + q, rr * cols + qq] = 1
    return row_standardize(csr_array(c))


def test_row_standardize() -> None:
    w = row_standardize(csr_array([[0, 1, 1], [1, 0, 0], [0, 0, 0]]))
    np.testing.assert_allclose(w.toarray(), [[0, 0.5, 0.5], [1, 0, 0], [0, 0, 0]])


def test_moran_hand_example() -> None:
    # Values 1..4 on a line: z = (-1.5, -0.5, 0.5, 1.5), lag = (-0.5, -0.5, 0.5, 0.5)
    # sum z_i lag_i = 2, sum z_i^2 = 5, S0 = n = 4  ->  I = 4/4 * 2/5 = 0.4
    result = moran([1, 2, 3, 4], _line(4), rng=_rng())
    assert result.i == pytest.approx(0.4)
    assert result.expected == pytest.approx(-1 / 3)


def test_checkerboard_has_perfect_negative_autocorrelation() -> None:
    values = [(r + q) % 2 for r in range(6) for q in range(6)]
    result = moran(values, _grid(6, 6, queen=False), rng=_rng())
    assert result.i == pytest.approx(-1)
    assert result.p_value < 0.01


def test_local_values_add_up_to_global() -> None:
    # Section 2.2: with row-standardized weights, sum_i I_i = n * I.
    values = _rng().uniform(0, 10, 49)
    w = _grid(7, 7, queen=True)
    local = local_moran(values, w, permutations=99, rng=_rng())
    assert local.local_i.sum() == pytest.approx(49 * moran(values, w, permutations=9).i)


def test_lisa_finds_high_and_low_clusters() -> None:
    # Left half low, right half high, plus a little noise.
    rows, cols = 10, 10
    values = np.array([float(q >= cols // 2) for r in range(rows) for q in range(cols)])
    values += _rng().normal(0, 0.05, values.size)
    w = _grid(rows, cols, queen=True)
    result = local_moran(values, w, rng=_rng())
    clusters = result.cluster.reshape(rows, cols)
    assert (clusters[:, 1] == LOW_LOW).all()
    assert (clusters[:, cols - 2] == HIGH_HIGH).all()
    assert moran(values, w, rng=_rng()).p_value == pytest.approx(1 / 1000)


def test_random_values_are_mostly_not_significant() -> None:
    values = _rng().normal(size=400)
    w = _grid(20, 20, queen=True)
    assert moran(values, w, rng=_rng()).p_value > 0.05
    result = local_moran(values, w, rng=_rng())
    # About alpha = 5 % false positives are expected.
    assert (result.cluster != NOT_SIGNIFICANT).mean() < 0.1
    assert ((result.p_value > 0) & (result.p_value <= 1)).all()


def test_constant_values_have_no_autocorrelation_defined() -> None:
    w = _line(5)
    assert np.isnan(moran([3, 3, 3, 3, 3], w).i)
    assert (local_moran([3, 3, 3, 3, 3], w).cluster == NOT_SIGNIFICANT).all()


def test_zone_cannot_be_its_own_neighbour() -> None:
    with pytest.raises(ValueError):
        moran([1, 2, 3], csr_array(np.eye(3)))


def test_queen_contiguity_counts_corner_neighbours() -> None:
    # 2 x 2 squares: with queen every square touches the other three.
    cells = gpd.GeoSeries([box(0, 0, 1, 1), box(1, 0, 2, 1), box(0, 1, 1, 2), box(1, 1, 2, 2)])
    c = queen_contiguity(cells).toarray()
    np.testing.assert_array_equal(c, 1 - np.eye(4))
    far = gpd.GeoSeries([box(0, 0, 1, 1), box(5, 5, 6, 6)])
    assert queen_contiguity(far).nnz == 0


def test_max_influence_hand_example() -> None:
    # Mean 1, z = (-1, -1, -1, 3): sum z^2 = 12 and the last zone has 9 / 12.
    assert max_influence([0, 0, 0, 4]) == pytest.approx(0.75)
    assert np.isnan(max_influence([2, 2, 2]))


def test_log_reduces_the_weight_of_an_outlier() -> None:
    # Smooth blocks along a line (clear clustering), then one outlier inside
    # the block of zeros, as El Pardo was among sections with no access.
    values = np.repeat([1.0, 2.0, 3.0, 0.0], 5)
    w = row_standardize(_line(20))
    assert moran(values, w, rng=_rng()).i > 0.7

    values[17] = 10.0
    raw, logged = values, np.log1p(values)
    assert moran(raw, w, rng=_rng()).i < 0
    assert moran(logged, w, rng=_rng()).i > 0
    assert max_influence(logged) < max_influence(raw) / 2

"""End-to-end pipeline for one city and one resource (health centres for now).

    uv run python -m city_resources.pipeline madrid

Steps: download raw data -> normalize -> walking network -> distance matrix
(census sections x facilities) -> 3SFCA/2SFCA and official assignment by section
-> aggregation by zone -> Gini, Moran's I, income relation -> GeoParquet (data/processed/<city>/) and
GeoJSON for the frontend (frontend/public/data/<city>/).

Every step reuses cached results, so re-running is cheap. Delete the
corresponding file (or pass --refresh) to recompute it.
"""

import argparse
import json
import logging
import time
import zlib
from datetime import UTC, datetime

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from city_resources import network, paths
from city_resources.cities import load_city
from city_resources.models.accessibility import (
    DECAYS,
    aggregate_to_zones,
    three_step_fca,
    two_step_fca,
)
from city_resources.models.assignment import link_groups, pooled_accessibility
from city_resources.models.autocorrelation import (
    local_moran,
    max_influence,
    moran,
    row_standardize,
)
from city_resources.models.inequality import (
    concentration_index,
    group_mean_ratio,
    quantile_groups,
    quantile_means,
    weighted_gini,
)
from city_resources.models.validation import compare_with_reference, nearest_allocation
from city_resources.sources import get_adapter
from city_resources.spatial_weights import queen_contiguity

log = logging.getLogger("pipeline")

# Catchment thresholds (walking metres) and decays computed for sensitivity
# analysis (open question 3 in docs/metodologia.md).
THRESHOLDS_M = (1000, 1500, 2000)
# Edge effect (section 1.9, D24), from the largest threshold d: supply within
# 3d and demand within 2d of the city in a straight line, and the walking
# network within 3d + d/2.
MAX_THRESHOLD_M = max(THRESHOLDS_M)
SUPPLY_BAND_M = 3 * MAX_THRESHOLD_M
DEMAND_BAND_M = 2 * MAX_THRESHOLD_M
NETWORK_BUFFER_M = SUPPLY_BAND_M + MAX_THRESHOLD_M // 2
DEFAULT_THRESHOLD_M = 1500
DEFAULT_DECAY = "gaussian"
# Accessibility models: the 3SFCA is the main one, the 2SFCA is kept for
# comparison (D20, sections 1.2 and 1.7).
METHODS = {"3sfca": three_step_fca, "2sfca": two_step_fca}
DEFAULT_METHOD = "3sfca"
# Accessibility is reported as capacity units (doctors, D17) per 10,000 inhabitants.
PER_POPULATION = 10_000
# Income relation (section 2.3, D22): income quantile groups, and the distance
# columns compared across them besides the accessibility indicators.
INCOME_GROUPS = 5
INCOME_DISTANCES = ("nearest_centre_m", "extra_distance_m")
# Age groups compared with the whole population (section 2.4, D23): name ->
# (first age, last age or None for open-ended). Under-14s match paediatrics.
AGE_GROUPS = {"age_0_13": (0, 13), "age_65_plus": (65, None), "age_80_plus": (80, None)}
# Fixed seed so the permutation p-values are reproducible (D16).
AUTOCORRELATION_SEED = 2026


def run(city_slug: str, *, refresh: bool = False) -> None:
    city = load_city(city_slug)
    adapter = get_adapter(city)
    raw, processed, web = (
        paths.raw_dir(city.slug),
        paths.processed_dir(city.slug),
        paths.web_data_dir(city.slug),
    )
    processed.mkdir(parents=True, exist_ok=True)
    web.mkdir(parents=True, exist_ok=True)

    log.info("Downloading raw data for %s", city.name)
    adapter.fetch(city, raw, force=refresh)

    zones = adapter.load_zones(city, raw)
    sections = adapter.load_sections(city, raw)
    _check_sections(zones, sections)
    centres = adapter.load_health_centres(city, raw)
    zones.to_parquet(processed / "zones.parquet")
    sections.to_parquet(processed / "sections.parquet")
    centres.to_parquet(processed / "health_centres.parquet")
    # Official health zones and the centre serving each one (D21); loading
    # them checks that the hand-built table still matches the centres.
    health_zones, health_zone_links = adapter.load_health_zones(city, raw, centres)
    health_zones.to_parquet(processed / "health_zones.parquet")
    health_zone_links.to_parquet(processed / "health_zone_links.parquet")
    log.info(
        "%d zones, %d census sections, %d health centres, %d health zones",
        len(zones),
        len(sections),
        len(centres),
        len(health_zones),
    )

    demand, supply, edge = _with_neighbours(adapter, city, raw, processed, zones, sections, centres)
    distances = _distances(city, zones, demand, supply, raw, processed, refresh=refresh)
    by_section = _section_accessibility(sections, demand, supply, distances)
    _official_accessibility(by_section, centres, distances, health_zones, health_zone_links)
    income_relation = None
    if hasattr(adapter, "load_section_income"):
        income, income_year = adapter.load_section_income(city, raw, sections)
        by_section = by_section.merge(income, on="section_id", how="left", validate="one_to_one")
        income_relation = _income_relation(by_section, list(income.columns[1:]), income_year)
    by_zone = _zone_accessibility(zones, by_section)
    validation = _validation(demand, supply, distances, centres)
    moran_by_level = {
        "sections": _autocorrelation(by_section),
        "zones": _autocorrelation(by_zone),
    }
    age_groups = None
    if hasattr(adapter, "load_section_age"):
        by_section = _add_age_groups(by_section, adapter.load_section_age(city, raw))
        age_groups = _age_group_access(by_section)
    by_section.to_parquet(processed / "accessibility_health_centres_sections.parquet")
    by_zone.to_parquet(processed / "accessibility_health_centres.parquet")

    summary = _summary(city.name, by_zone, by_section, centres, moran_by_level)
    summary["validation"] = validation
    summary["income"] = income_relation
    summary["age_groups"] = age_groups
    summary["edge"] = edge
    _export_web(by_zone, by_section, supply, summary, web)
    default = summary["default"]
    log.info(
        "Done. %s: Gini %.3f by section, %.3f by zone; Moran's I %.3f by section, %.3f by zone",
        default,
        summary["gini"]["sections"][default],
        summary["gini"]["zones"][default],
        summary["moran"]["sections"][default]["i"],
        summary["moran"]["zones"][default]["i"],
    )
    log.info(
        "Validation against assigned population (%d centres): Spearman %.2f for %s, "
        "%.2f for the nearest centre",
        validation["centres"],
        validation["indicators"][default]["demand"]["spearman"],
        default,
        validation["nearest"]["spearman"],
    )


def _check_sections(zones: gpd.GeoDataFrame, sections: gpd.GeoDataFrame) -> None:
    unknown = set(sections["zone_id"]) - set(zones["zone_id"])
    if unknown:
        raise ValueError(f"Census sections in unknown zones: {sorted(unknown)}")
    empty = set(zones["zone_id"]) - set(sections["zone_id"])
    if empty:
        raise ValueError(f"Zones without census sections: {sorted(empty)}")


def _origins(units: gpd.GeoDataFrame) -> gpd.GeoSeries:
    """One representative point per demand unit: its centroid, or a point
    inside the polygon when the centroid falls outside it (section 1.4)."""
    centroids = units.geometry.centroid
    inside = centroids.within(units.geometry)
    return centroids.where(inside, units.geometry.representative_point())


def _with_neighbours(adapter, city, raw, processed, zones, sections, centres):
    """Demand units and facilities used in the computation: the city's plus
    those of the neighbouring municipalities within the edge bands (section
    1.9, D24), when the adapter provides them.

    Returns (demand, supply, summary of what was added). `demand` and `supply`
    have an `in_city` column and list the city's units first, in their order.
    """
    demand = sections[["section_id", "population", "geometry"]].assign(in_city=True)
    supply = centres.assign(in_city=True)
    if not hasattr(adapter, "load_neighbour_centres"):
        return demand, supply, None

    boundary = zones.union_all()
    outside_centres = adapter.load_neighbour_centres(city, raw, boundary, SUPPLY_BAND_M)
    outside = adapter.load_neighbour_sections(city, raw, boundary, DEMAND_BAND_M)
    # Same demand point as in the distances, so that the band is exact.
    outside = outside[_origins(outside).distance(boundary) <= DEMAND_BAND_M].reset_index(drop=True)
    outside_centres.to_parquet(processed / "neighbour_health_centres.parquet")
    outside.to_parquet(processed / "neighbour_sections.parquet")
    demand = pd.concat(
        [demand, outside[["section_id", "population", "geometry"]].assign(in_city=False)],
        ignore_index=True,
    )
    supply = pd.concat([supply, outside_centres.assign(in_city=False)], ignore_index=True)
    for frame, key in ((demand, "section_id"), (supply, "facility_id")):
        if frame[key].duplicated().any():
            raise ValueError(f"Duplicated {key} between the city and its neighbours")
    log.info(
        "Edge effect: %d centres (%d doctors) and %d census sections (%d inhabitants) "
        "from %d neighbouring municipalities",
        len(outside_centres),
        outside_centres["capacity"].sum(),
        len(outside),
        outside["population"].sum(),
        outside["municipality_name"].nunique(),
    )
    edge = {
        "supply_band_m": SUPPLY_BAND_M,
        "demand_band_m": DEMAND_BAND_M,
        "facilities": len(outside_centres),
        "capacity": float(outside_centres["capacity"].sum()),
        "sections": len(outside),
        "population": int(outside["population"].sum()),
        "population_date": str(outside["population_date"].iloc[0]),
        "municipalities": int(outside["municipality_name"].nunique()),
    }
    return demand, supply, edge


def _distances(city, zones, demand, supply, raw, processed, *, refresh: bool) -> pd.DataFrame:
    """Walking distance (m) from every demand unit to every facility, cached."""
    path = processed / "distances_health_centres_sections.parquet"
    if path.exists() and not refresh:
        distances = pd.read_parquet(path)
        same_units = set(distances.index) == set(demand["section_id"])
        same_centres = set(distances.columns) == set(supply["facility_id"])
        if same_units and same_centres:
            return distances
        log.info("Cached distances do not match the current data; recomputing")

    area = zones.union_all().buffer(NETWORK_BUFFER_M)
    log.info("Loading walking network (first run downloads it from OpenStreetMap)…")
    t0 = time.perf_counter()
    # The cache name carries the buffer, so that changing it downloads again.
    cache = raw / f"osm_walk_{NETWORK_BUFFER_M}m.graphml"
    graph = network.load_walk_graph(area, city.metric_crs, cache)
    log.info(
        "Network: %d nodes, %d edges (%.0f s)",
        graph.number_of_nodes(),
        graph.number_of_edges(),
        time.perf_counter() - t0,
    )

    t0 = time.perf_counter()
    matrix = network.distance_matrix(graph, _origins(demand), supply.geometry)
    log.info("Distance matrix %s computed in %.0f s", matrix.shape, time.perf_counter() - t0)
    distances = pd.DataFrame(matrix, index=demand["section_id"], columns=supply["facility_id"])
    distances.to_parquet(path)
    return distances


def _section_accessibility(sections, demand, supply, distances: pd.DataFrame) -> gpd.GeoDataFrame:
    """Every model, decay and threshold, with census sections as demand units
    (sections 1.1-1.2 and 1.7). Computed over the city and its neighbours
    (section 1.9) and reported for the city's sections only."""
    d = distances.loc[demand["section_id"], supply["facility_id"]].to_numpy()
    in_city = demand["in_city"].to_numpy()
    if (
        not demand.loc[in_city, "section_id"]
        .reset_index(drop=True)
        .equals(sections["section_id"].reset_index(drop=True))
    ):
        raise ValueError("The demand units must start with the city's sections, in order")
    result = sections.copy()
    # The nearest centre may be in a neighbouring municipality.
    result["nearest_centre_m"] = d[in_city].min(axis=1)
    for column, res in _variants(demand["population"], supply["capacity"], d):
        result[column] = res.accessibility[in_city] * PER_POPULATION
    return result


def _variants(population, capacity, d: np.ndarray):
    """Yield (indicator column, accessibility result) for every model, decay and threshold."""
    for method_name, method in METHODS.items():
        for decay_name, decay in DECAYS.items():
            for d0 in THRESHOLDS_M:
                res = method(population, capacity, d, d0=d0, decay=decay)
                yield _column(method_name, decay_name, d0), res


def _validation(demand, supply, distances: pd.DataFrame, centres: gpd.GeoDataFrame) -> dict:
    """Compare the demand the model attributes to each of the city's centres
    with its assigned population (section 1.6, D19). The demand includes the
    neighbouring sections; the neighbouring centres are left out of the
    comparison, since their own demand is cut by the band (section 1.9).

    Adds `nearest_population` to `supply` and `centres` in place."""
    d = distances.loc[demand["section_id"], supply["facility_id"]].to_numpy()
    population = demand["population"].to_numpy()
    capacity = supply["capacity"].to_numpy()
    in_city = supply["in_city"].to_numpy()
    assigned = supply["assigned_population"].to_numpy()[in_city]

    def metrics(model) -> dict:
        result = compare_with_reference(np.asarray(model)[in_city], assigned)
        return {
            "spearman": round(result.spearman, 4),
            "typical_relative_error": round(result.typical_relative_error, 4),
        }

    nearest = nearest_allocation(population, d).round().astype(int)
    supply["nearest_population"] = nearest
    centres["nearest_population"] = nearest[in_city]
    indicators = {}
    for column, res in _variants(population, capacity, d):
        indicators[column] = {
            "demand": metrics(res.catchment_demand),
            # R_j against S_j / N_j; both carry S_j, which inflates the correlation.
            "ratio": {
                "spearman": round(
                    compare_with_reference(
                        res.supply_ratio[in_city], capacity[in_city] / assigned
                    ).spearman,
                    4,
                )
            },
        }
    return {
        "reference": "population assigned to each centre (SERMAS, Observatorio de Resultados)",
        "centres": int((~np.isnan(assigned)).sum()),
        "assigned_population": int(np.nansum(assigned)),
        "nearest": metrics(nearest),
        "indicators": indicators,
    }


def _official_accessibility(
    sections: gpd.GeoDataFrame,
    centres: gpd.GeoDataFrame,
    distances: pd.DataFrame,
    health_zones: gpd.GeoDataFrame,
    links: pd.DataFrame,
) -> None:
    """Accessibility under the official health zone assignment (section 1.8, D21).

    Adds to `sections` in place: `access_official`, `health_zone`,
    `official_fallback` (the zone has no centre in the table, so the section
    goes to the group of its nearest centre), `assigned_centre_m` and
    `extra_distance_m`.
    """
    d = distances.loc[sections["section_id"], centres["facility_id"]].to_numpy()
    points = gpd.GeoDataFrame(geometry=sections.representative_point(), crs=sections.crs)
    joined = gpd.sjoin(points, health_zones[["zone_code", "geometry"]], predicate="within")
    zone_of_section = joined["zone_code"].reindex(sections.index)
    if zone_of_section.isna().any() or joined.index.duplicated().any():
        raise ValueError("Every census section must fall in exactly one health zone")

    zone_index = {code: k for k, code in enumerate(health_zones["zone_code"])}
    centre_index = {fid: j for j, fid in enumerate(centres["facility_id"])}
    zone_group, centre_group = link_groups(
        len(health_zones),
        len(centres),
        links["zone_code"].map(zone_index),
        links["facility_id"].map(centre_index),
    )
    group = zone_group[zone_of_section.map(zone_index).to_numpy()]
    fallback = ~np.isin(group, centre_group)
    group[fallback] = centre_group[d[fallback].argmin(axis=1)]

    sections["health_zone"] = zone_of_section.to_numpy()
    sections["official_fallback"] = fallback
    sections["access_official"] = (
        pooled_accessibility(sections["population"], centres["capacity"], group, centre_group)
        * PER_POPULATION
    )
    in_group = centre_group[np.newaxis, :] == group[:, np.newaxis]  # (n, m)
    sections["assigned_centre_m"] = np.where(in_group, d, np.inf).min(axis=1)
    # Against the nearest centre wherever it is, also in a neighbouring
    # municipality (section 1.9).
    sections["extra_distance_m"] = sections["assigned_centre_m"] - sections["nearest_centre_m"]


def _income_relation(by_section: gpd.GeoDataFrame, measures: list[str], year: int) -> dict:
    """Accessibility and distances by income of the section (section 2.3, D22).

    For each income measure (the first is the main one): the concentration
    index, the Spearman correlation and the mean by income quintile of every
    indicator, plus the concentration index and quintile means of the distance
    columns. By census section only.
    """
    population = by_section["population"]

    def describe(values: pd.Series, income: pd.Series, digits: int) -> dict:
        means = quantile_means(values, income, population, INCOME_GROUPS)
        return {
            "concentration": round(concentration_index(values, income, population), 4),
            "quantile_means": [round(float(v), digits) for v in means],
        }

    result: dict = {"year": year, "main": measures[0], "groups": INCOME_GROUPS, "measures": {}}
    for measure in measures:
        income = by_section[measure]
        indicators = {}
        for column in _indicators(by_section):
            indicators[column] = describe(by_section[column], income, 3)
            indicators[column]["spearman"] = round(
                float(spearmanr(by_section[column], income).statistic), 4
            )
        result["measures"][measure] = {
            "quantile_income": [
                round(float(v)) for v in quantile_means(income, income, population, INCOME_GROUPS)
            ],
            "quantile_population": np.bincount(
                quantile_groups(income, population, INCOME_GROUPS),
                weights=population,
                minlength=INCOME_GROUPS,
            )
            .astype(int)
            .tolist(),
            "indicators": indicators,
            "distances": {c: describe(by_section[c], income, 1) for c in INCOME_DISTANCES},
        }
    return result


def _add_age_groups(by_section: gpd.GeoDataFrame, ages: pd.DataFrame) -> gpd.GeoDataFrame:
    """Add a `population_<group>` column per age group in AGE_GROUPS (D23)."""
    totals = ages.groupby("section_id")["population"].sum()
    expected = by_section.set_index("section_id")["population"]
    if not totals.reindex(expected.index).eq(expected).all():
        raise ValueError("Population by age does not add up to the section population")
    columns = {}
    for group, (first, last) in AGE_GROUPS.items():
        in_group = ages["age"] >= first
        if last is not None:
            in_group &= ages["age"] <= last
        counts = ages[in_group].groupby("section_id")["population"].sum()
        columns[f"population_{group}"] = (
            counts.reindex(by_section["section_id"]).fillna(0).astype(int).to_numpy()
        )
    return by_section.assign(**columns)


def _age_group_access(by_section: gpd.GeoDataFrame) -> dict:
    """Accessibility and distances of each age group against the whole
    population (section 2.4, D23). By census section only."""
    population = by_section["population"].to_numpy(dtype=float)

    def shares(weights: np.ndarray, column: str) -> dict:
        total = weights.sum()
        return {
            "zero_access_share": round(float(weights[by_section[column] == 0].sum() / total), 4),
            "low_low_share": round(
                float(weights[by_section[f"lisa_{column}"] == "low-low"].sum() / total), 4
            ),
        }

    def distances(weights: np.ndarray) -> dict:
        return {
            c: round(float(np.average(by_section[c], weights=weights)), 1) for c in INCOME_DISTANCES
        }

    result: dict = {
        "total": {
            "population": int(population.sum()),
            "indicators": {c: shares(population, c) for c in _indicators(by_section)},
            "distances": distances(population),
        },
        "groups": {},
    }
    for group, (first, last) in AGE_GROUPS.items():
        weights = by_section[f"population_{group}"].to_numpy(dtype=float)
        indicators = {}
        for column in _indicators(by_section):
            values = by_section[column]
            indicators[column] = {
                "mean": round(float(np.average(values, weights=weights)), 3),
                "ratio": round(group_mean_ratio(values, weights, population), 4),
                **shares(weights, column),
            }
        result["groups"][group] = {
            "first_age": first,
            "last_age": last,
            "population": int(weights.sum()),
            "indicators": indicators,
            "distances": distances(weights),
        }
    return result


def _zone_accessibility(zones, by_section: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Population-weighted mean of the sections of each zone (section 1.4)."""
    result = zones.set_index("zone_id")
    distances_m = ["nearest_centre_m", "assigned_centre_m", "extra_distance_m"]
    for column in [*distances_m, *_indicators(by_section)]:
        ids, values, population = aggregate_to_zones(
            by_section[column], by_section["population"], by_section["zone_id"]
        )
        result.loc[ids, column] = values
    result.loc[ids, "population"] = population.astype(int)
    result["population"] = result["population"].astype(int)
    result["population_date"] = by_section["population_date"].iloc[0]
    columns = ["name", "district_id", "district_name", "population", "population_date"]
    others = [c for c in result.columns if c not in columns and c != "geometry"]
    return result[[*columns, *others, "geometry"]].reset_index()


def _autocorrelation(units: gpd.GeoDataFrame) -> dict:
    """Global Moran's I per indicator, and a LISA cluster column `lisa_<indicator>`
    added to `units` in place (section 2.2, D16).

    Also the robustness checks of D18: Moran's I on log(1 + A) and the largest
    share of a single zone in sum_i z_i^2.
    """
    weights = row_standardize(queen_contiguity(units.geometry))
    result = {}
    for column in _indicators(units):
        # One generator per indicator and statistic, seeded from its name, so
        # that p-values do not depend on which other indicators are computed
        # or in which order.
        rng = _rng(column)
        global_i = moran(units[column], weights, rng=rng)
        log_i = moran(np.log1p(units[column]), weights, rng=_rng(f"{column}_log"))
        result[column] = {
            "i": round(global_i.i, 4),
            "expected": round(global_i.expected, 5),
            "p_value": global_i.p_value,
            "log": {"i": round(log_i.i, 4), "p_value": log_i.p_value},
            "max_influence": round(max_influence(units[column]), 4),
        }
        units[f"lisa_{column}"] = local_moran(units[column], weights, rng=rng).cluster
    return result


def _rng(name: str) -> np.random.Generator:
    """Generator seeded from AUTOCORRELATION_SEED and a name (stable across runs)."""
    return np.random.default_rng([AUTOCORRELATION_SEED, zlib.crc32(name.encode())])


def _indicators(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if c.startswith("access_")]


def _column(method: str, decay: str, d0: int) -> str:
    return f"access_{method}_{decay}_{d0}"


def _summary(city_name: str, by_zone, by_section, centres, moran_by_level: dict) -> dict:
    columns = _indicators(by_section)
    population = by_section["population"]
    return {
        "city": city_name,
        "resource": "health_centres",
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "zones": len(by_zone),
        "sections": len(by_section),
        "facilities": len(centres),
        "population": int(population.sum()),
        "population_date": str(by_section["population_date"].iloc[0]),
        "units": f"doctors (family medicine + paediatrics) per {PER_POPULATION:,} inhabitants",
        "default": _column(DEFAULT_METHOD, DEFAULT_DECAY, DEFAULT_THRESHOLD_M),
        "indicators": columns,
        "gini": {
            level: {c: round(weighted_gini(df[c], df["population"]), 4) for c in columns}
            for level, df in (("sections", by_section), ("zones", by_zone))
        },
        # Counted by census section (section 1.4).
        "zero_access_population": {c: int(population[by_section[c] == 0].sum()) for c in columns},
        # sum_i P_i A_i: equals the total capacity when no supply is lost (section 1.3).
        "supply_reached": {
            c: round(float((population * by_section[c]).sum() / PER_POPULATION), 2) for c in columns
        },
        "total_capacity": float(centres["capacity"].sum()),
        "moran": moran_by_level,
        "lisa_clusters": {
            level: {
                c: {k: int(v) for k, v in df[f"lisa_{c}"].value_counts().items()} for c in columns
            }
            for level, df in (("sections", by_section), ("zones", by_zone))
        },
    }


def _to_web(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    out = gdf.copy()
    # Inhabitants per km2, measured in the metric CRS. Only used by the map to
    # fade sparsely populated areas, so it is not part of the processed data.
    out["density"] = (out["population"] / (out.geometry.area / 1e6)).round(1)
    out = out.to_crs("EPSG:4326")
    out["nearest_centre_m"] = out["nearest_centre_m"].replace(np.inf, None)
    # Round to keep files small: ~1 m precision is plenty for display.
    out.geometry = out.geometry.set_precision(1e-5)
    return out


def _export_web(by_zone, by_section, centres, summary: dict, web) -> None:
    _to_web(by_zone).to_file(web / "zones_health_centres.geojson", driver="GeoJSON")
    # Sections carry the names of their zone so the map popup can show them.
    names = by_zone[["zone_id", "name", "district_name"]]
    sections = by_section.merge(names, on="zone_id", how="left")
    _to_web(sections).to_file(web / "sections_health_centres.geojson", driver="GeoJSON")
    centres.to_crs("EPSG:4326").to_file(web / "health_centres.geojson", driver="GeoJSON")
    (web / "summary_health_centres.json").write_text(json.dumps(summary, indent=2), "utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("city", help="city slug, e.g. madrid")
    parser.add_argument(
        "--refresh", action="store_true", help="re-download data and recompute everything"
    )
    args = parser.parse_args()
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(name)s: %(message)s", datefmt="%H:%M:%S"
    )
    run(args.city, refresh=args.refresh)


if __name__ == "__main__":
    main()

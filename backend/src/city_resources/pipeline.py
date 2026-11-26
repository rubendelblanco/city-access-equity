"""End-to-end pipeline for one city and one resource (health centres for now).

    uv run python -m city_resources.pipeline madrid

Steps: download raw data -> normalize -> walking network -> distance matrix
(census sections x facilities) -> 3SFCA/2SFCA and official assignment by section
-> aggregation by zone -> Gini, Moran's I, income relation -> location of new centres
(p-median, MCLP, equity) -> GeoParquet (data/processed/<city>/) and
GeoJSON for the frontend (frontend/public/data/<city>/).

Every step reuses cached results, so re-running is cheap. Delete the
corresponding file (or pass --refresh) to recompute it.
"""

import argparse
import hashlib
import json
import logging
import time
import zlib
from datetime import UTC, datetime

import geopandas as gpd
import numpy as np
import pandas as pd

from city_resources import network, paths
from city_resources.cities import load_city
from city_resources.models.accessibility import (
    DECAYS,
    ExpansionThreeStepFCA,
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
from city_resources.models.demand import (
    GROUPS,
    demand_weights,
    estimate_visit_rates,
    pooled_weight,
    weighted_demand,
)
from city_resources.models.heuristics import greedy as equity_greedy
from city_resources.models.heuristics import simulated_annealing, swap_local_search
from city_resources.models.inequality import (
    bootstrap_p_value,
    cluster_bootstrap,
    group_mean_ratio,
    income_statistics,
    percentile_interval,
    quantile_groups,
    quantile_means,
    weighted_gini,
)
from city_resources.models.location import (
    greedy_max_coverage,
    greedy_p_median,
    max_coverage,
    p_median,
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
# 3SFCA with age-weighted demand (section 1.10, D27): an extra model, computed
# when the adapter provides ages and primary care activity. Its age groups
# (first age, last age or None), in the order of models.demand.GROUPS.
AGE_WEIGHTED_METHOD = "3sfca_age"
DEMAND_AGE_GROUPS = {"children": (0, 13), "adults": (14, 64), "older": (65, None)}
# Ages pooled with the children in the INE share of under-18s of the
# neighbouring sections.
UNDER_18_ADULTS = (14, 17)
# Accessibility is reported as capacity units (doctors, D17) per 10,000 inhabitants.
PER_POPULATION = 10_000
# Income relation (section 2.3, D22): income quantile groups, and the distance
# columns compared across them besides the accessibility indicators.
INCOME_GROUPS = 5
# Reference distances compared with the threshold (section 1.11, D29): the
# urban planning standard (600 m), the municipal 15-minute walk (1200 m) and
# the thresholds computed; and the percentiles reported.
DISTANCE_PROFILE_M = (600, 1000, 1200, 1500, 2000)
DISTANCE_PERCENTILES = (50, 75, 90, 95)
INCOME_DISTANCES = ("nearest_centre_m", "extra_distance_m")
# Inference on the income relation (section 2.3, D28): replicates of the
# bootstrap that resamples whole zones, and the level of its intervals.
INCOME_BOOTSTRAP = 2000
INCOME_LEVEL = 0.95
# (field of IncomeStatistics, name in the summary, value under "no relation")
INCOME_STATISTICS = (
    ("concentration", "concentration", 0.0),
    ("quantile_ratio", "ratio", 1.0),
    ("spearman", "spearman", 0.0),
)
# Age groups compared with the whole population (section 2.4, D23): name ->
# (first age, last age or None for open-ended). Under-14s match paediatrics.
AGE_GROUPS = {"age_0_13": (0, 13), "age_65_plus": (65, None), "age_80_plus": (80, None)}
# Location of new centres (sections 3.0-3.3, D25): solutions for k = 1..MAX,
# coverage within the default threshold, evaluated with the default indicator.
NEW_CENTRES_MAX = 10
# Location models: name -> (exact, greedy, needs the coverage threshold)
LOCATION_MODELS = {
    "coverage": (max_coverage, greedy_max_coverage, True),
    "distance": (p_median, greedy_p_median, False),
}
# Equity objective (section 3.4, D26): seeds and schedule of the simulated
# annealing, and the cache of its results (bump the version when the
# heuristics change, so the cache is recomputed).
EQUITY_SEEDS = (0, 1, 2)
EQUITY_ANNEALING = {"steps": 20_000, "t_start": 1e-3, "t_end": 1e-6}
EQUITY_CACHE = "location_equity.json"
EQUITY_VERSION = 1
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
    ages = adapter.load_section_age(city, raw) if hasattr(adapter, "load_section_age") else None
    age_weighted = None
    if ages is not None and hasattr(adapter, "load_primary_care_activity"):
        demand, supply, age_weighted = _age_weighted_demand(
            ages, adapter.load_primary_care_activity(city, raw), demand, supply
        )
    graph = _WalkGraph(city, zones, raw)
    origins = _origins(demand).set_axis(demand["section_id"])
    distances = _distances(
        graph,
        processed / "distances_health_centres_sections.parquet",
        origins,
        supply.geometry.set_axis(supply["facility_id"]),
        refresh=refresh,
    )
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
    if ages is not None:
        by_section = _add_age_groups(by_section, ages)
        age_groups = _age_group_access(by_section)
    candidates = _origins(sections).set_axis(sections["section_id"])
    candidate_distances = _distances(
        graph,
        processed / "distances_health_centres_candidates.parquet",
        origins,
        candidates,
        refresh=refresh,
    )
    optimization, scenarios = _optimization(
        zones,
        by_section,
        demand,
        supply,
        distances,
        candidate_distances,
        centres,
        processed,
        refresh=refresh,
    )
    by_section.to_parquet(processed / "accessibility_health_centres_sections.parquet")
    by_zone.to_parquet(processed / "accessibility_health_centres.parquet")

    summary = _summary(city.name, by_zone, by_section, centres, moran_by_level)
    summary["validation"] = validation
    summary["income"] = income_relation
    summary["age_groups"] = age_groups
    summary["age_weighted_demand"] = age_weighted
    summary["edge"] = edge
    summary["distance_profile"] = _distance_profile(by_section)
    summary["optimization"] = optimization
    _export_web(by_zone, by_section, supply, summary, web)
    (web / "scenarios_health_centres.json").write_text(json.dumps(scenarios), "utf-8")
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
    # The age shares, when given, feed the age-weighted demand (section 1.10).
    shares = [c for c in ("share_under_18", "share_65_plus") if c in outside]
    demand = pd.concat(
        [demand, outside[["section_id", "population", *shares, "geometry"]].assign(in_city=False)],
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


class _WalkGraph:
    """The walking network, loaded only if some distance is not cached."""

    def __init__(self, city, zones, raw) -> None:
        self._city, self._zones, self._raw = city, zones, raw
        self._graph = None

    def get(self):
        if self._graph is None:
            area = self._zones.union_all().buffer(NETWORK_BUFFER_M)
            log.info("Loading walking network (first run downloads it from OpenStreetMap)…")
            t0 = time.perf_counter()
            # The cache name carries the buffer, so that changing it downloads again.
            cache = self._raw / f"osm_walk_{NETWORK_BUFFER_M}m.graphml"
            self._graph = network.load_walk_graph(area, self._city.metric_crs, cache)
            log.info(
                "Network: %d nodes, %d edges (%.0f s)",
                self._graph.number_of_nodes(),
                self._graph.number_of_edges(),
                time.perf_counter() - t0,
            )
        return self._graph


def _distances(
    graph: _WalkGraph, path, origins: gpd.GeoSeries, destinations: gpd.GeoSeries, *, refresh: bool
) -> pd.DataFrame:
    """Walking distance (m) from every origin to every destination (indexed
    by id), cached at `path`."""
    if path.exists() and not refresh:
        distances = pd.read_parquet(path)
        same_origins = set(distances.index) == set(origins.index)
        same_destinations = set(distances.columns) == set(destinations.index)
        if same_origins and same_destinations:
            return distances
        log.info("Cached %s does not match the current data; recomputing", path.name)

    t0 = time.perf_counter()
    matrix = network.distance_matrix(graph.get(), origins, destinations)
    log.info("Distance matrix %s computed in %.0f s", matrix.shape, time.perf_counter() - t0)
    distances = pd.DataFrame(matrix, index=origins.index, columns=destinations.index)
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
    if "weighted_population" in demand:
        result["weighted_population"] = demand["weighted_population"].to_numpy()[in_city]
    for _, column, res in _variants(demand, supply["capacity"], d):
        result[column] = res.accessibility[in_city] * PER_POPULATION
    return result


def _variants(demand: pd.DataFrame, capacity, d: np.ndarray):
    """Yield (model, indicator column, accessibility result) for every model,
    decay and threshold, and the age-weighted 3SFCA when `demand` has a
    `weighted_population` column (section 1.10)."""
    models = [(name, method, demand["population"]) for name, method in METHODS.items()]
    if "weighted_population" in demand:
        models.append((AGE_WEIGHTED_METHOD, three_step_fca, demand["weighted_population"]))
    for method_name, method, population in models:
        for decay_name, decay in DECAYS.items():
            for d0 in THRESHOLDS_M:
                res = method(population, capacity, d, d0=d0, decay=decay)
                yield method_name, _column(method_name, decay_name, d0), res


def _age_weighted_demand(ages: pd.DataFrame, activity: pd.DataFrame, demand, supply):
    """Age-weighted demand of every demand unit and assigned population of
    every centre (section 1.10, D27).

    Returns (`demand` with `weighted_population`, `supply` with
    `assigned_weighted`, summary of the rates and weights)."""
    rates = estimate_visit_rates(
        *(activity[c] for c in (*GROUPS, "paediatric_visits", "family_visits"))
    )
    in_city = demand["in_city"].to_numpy()
    sections = demand.loc[in_city, "section_id"]
    by_group = _population_by_age(ages, DEMAND_AGE_GROUPS).reindex(sections).fillna(0)
    if not np.array_equal(by_group.sum(axis=1).to_numpy(), demand.loc[in_city, "population"]):
        raise ValueError("Population by age does not add up to the section population")
    city_groups = by_group.sum().to_numpy()
    weights = demand_weights(rates.as_array(), city_groups)
    weighted = np.empty(len(demand))
    weighted[in_city] = weighted_demand(by_group.to_numpy(), weights)

    teens = float(_population_by_age(ages, {"teens": UNDER_18_ADULTS})["teens"].sum())
    under_18 = pooled_weight(weights[:2], [city_groups[0], teens])
    if (~in_city).any():
        outside = demand.loc[~in_city]
        young, old = outside["share_under_18"].to_numpy(), outside["share_65_plus"].to_numpy()
        groups = outside["population"].to_numpy()[:, None] * np.column_stack(
            [young, 1 - young - old, old]
        )
        weighted[~in_city] = weighted_demand(groups, [under_18, weights[1], weights[2]])

    assigned = supply[[f"assigned_{g}" for g in GROUPS]].to_numpy(dtype=float) @ weights
    summary = {
        "source": "SERMAS, Observatorio de Resultados (every primary care centre of the region)",
        "facilities": rates.facilities,
        "r_squared": round(rates.r_squared, 4),
        "groups": {
            g: {
                "first_age": first,
                "last_age": last,
                "population": int(p),
                "visit_rate": round(float(f), 3),
                "weight": round(float(w), 4),
            }
            for (g, (first, last)), p, f, w in zip(
                DEMAND_AGE_GROUPS.items(), city_groups, rates.as_array(), weights, strict=True
            )
        },
        "under_18_weight": round(under_18, 4),
        "weighted_population": round(float(weighted[in_city].sum()), 1),
        "neighbour_weighted_population": round(float(weighted[~in_city].sum()), 1),
        "neighbour_population": int(demand.loc[~in_city, "population"].sum()),
    }
    log.info(
        "Age weights (visits per person: %s): %s",
        ", ".join(f"{g} {f:.2f}" for g, f in zip(GROUPS, rates.as_array(), strict=True)),
        ", ".join(f"{g} {w:.3f}" for g, w in zip(GROUPS, weights, strict=True)),
    )
    return (
        demand.assign(weighted_population=weighted),
        supply.assign(assigned_weighted=assigned),
        summary,
    )


def _population_by_age(ages: pd.DataFrame, groups: dict) -> pd.DataFrame:
    """Population of each census section (rows) in each age group (columns),
    with groups given as name -> (first age, last age or None)."""
    columns = {}
    for group, (first, last) in groups.items():
        in_group = ages["age"] >= first
        if last is not None:
            in_group &= ages["age"] <= last
        columns[group] = ages[in_group].groupby("section_id")["population"].sum()
    return pd.DataFrame(columns).fillna(0)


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
    if "weighted_population" in demand and "assigned_weighted" not in supply:
        raise ValueError("The age-weighted demand needs the weighted assigned population")
    assigned = supply["assigned_population"].to_numpy()[in_city]
    # The age-weighted model is compared with the assigned population weighted
    # alike (section 1.10).
    references = {AGE_WEIGHTED_METHOD: supply.get("assigned_weighted")}

    def metrics(model, reference=assigned) -> dict:
        result = compare_with_reference(np.asarray(model)[in_city], reference)
        return {
            "spearman": round(result.spearman, 4),
            "typical_relative_error": round(result.typical_relative_error, 4),
        }

    nearest = nearest_allocation(population, d).round().astype(int)
    supply["nearest_population"] = nearest
    centres["nearest_population"] = nearest[in_city]
    indicators = {}
    for method, column, res in _variants(demand, capacity, d):
        reference = assigned
        if references.get(method) is not None:
            reference = references[method].to_numpy()[in_city]
        indicators[column] = {
            "demand": metrics(res.catchment_demand, reference),
            # R_j against S_j / N_j; both carry S_j, which inflates the correlation.
            "ratio": {
                "spearman": round(
                    compare_with_reference(
                        res.supply_ratio[in_city], capacity[in_city] / reference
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
    columns. Each statistic comes with its bootstrap interval and p-value,
    resampling whole zones (D28). By census section only.
    """
    population = by_section["population"].to_numpy(dtype=float)
    indicators = _indicators(by_section)
    columns = [*indicators, *INCOME_DISTANCES]
    values = by_section[columns].to_numpy(dtype=float)
    replicates = list(
        cluster_bootstrap(by_section["zone_id"], INCOME_BOOTSTRAP, _rng("income_bootstrap"))
    )

    def rounded(values) -> list[float]:
        return [round(float(v), 4) for v in values]

    result: dict = {
        "year": year,
        "main": measures[0],
        "groups": INCOME_GROUPS,
        "bootstrap": {
            "replicates": INCOME_BOOTSTRAP,
            "level": INCOME_LEVEL,
            "blocks": int(by_section["zone_id"].nunique()),
        },
        "measures": {},
    }
    for measure in measures:
        income = by_section[measure].to_numpy(dtype=float)
        point = income_statistics(values, income, population, INCOME_GROUPS)
        samples = [
            income_statistics(values[i], income[i], population[i], INCOME_GROUPS)
            for i in replicates
        ]
        # One entry per column: quantile means, then each statistic with its
        # interval and p-value (only the concentration index for distances).
        entries = [
            {
                "quantile_means": [
                    round(float(v), 3 if k < len(indicators) else 1)
                    for v in quantile_means(values[:, k], income, population, INCOME_GROUPS)
                ]
            }
            for k in range(len(columns))
        ]
        for field, name, null in INCOME_STATISTICS:
            draws = np.array([getattr(s, field) for s in samples])
            estimate = getattr(point, field)
            ci = percentile_interval(draws, INCOME_LEVEL).T
            p = bootstrap_p_value(draws, null)
            for k, entry in enumerate(entries):
                if name != "concentration" and k >= len(indicators):
                    continue
                entry[name] = round(float(estimate[k]), 4)
                entry[f"{name}_ci"] = rounded(ci[k])
                entry[f"{name}_p"] = round(float(p[k]), 4)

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
            "indicators": dict(zip(indicators, entries, strict=False)),
            "distances": dict(zip(INCOME_DISTANCES, entries[len(indicators) :], strict=True)),
        }
    return result


def _add_age_groups(by_section: gpd.GeoDataFrame, ages: pd.DataFrame) -> gpd.GeoDataFrame:
    """Add a `population_<group>` column per age group in AGE_GROUPS (D23)."""
    totals = ages.groupby("section_id")["population"].sum()
    expected = by_section.set_index("section_id")["population"]
    if not totals.reindex(expected.index).eq(expected).all():
        raise ValueError("Population by age does not add up to the section population")
    counts = _population_by_age(ages, AGE_GROUPS).reindex(by_section["section_id"]).fillna(0)
    columns = {f"population_{g}": counts[g].astype(int).to_numpy() for g in AGE_GROUPS}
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


def _optimization(
    zones,
    by_section,
    demand,
    supply,
    distances,
    candidate_distances,
    centres,
    processed,
    *,
    refresh: bool,
) -> tuple[dict, dict]:
    """Where to open k new centres (sections 3.0-3.4, D25, D26).

    For k = 1..NEW_CENTRES_MAX, solves the MCLP and the p-median exactly and
    greedily, and the equity objective with heuristics, and evaluates the best
    solution of each with the default indicator, new centres having the median
    capacity of the city's centres. Returns (summary, per-unit accessibility
    of every reported solution for the map).
    """
    method, decay, d0 = DEFAULT_METHOD, DEFAULT_DECAY, DEFAULT_THRESHOLD_M
    indicator = _column(method, decay, d0)
    in_city = demand["in_city"].to_numpy()
    population = by_section["population"].to_numpy(dtype=float)
    current = by_section["nearest_centre_m"].to_numpy()
    # Candidates are the city's sections: rows are every demand unit (the
    # neighbours count in the evaluation), the objective uses the city's rows.
    to_candidates = candidate_distances.loc[demand["section_id"], by_section["section_id"]]
    d_all = to_candidates.to_numpy()
    d_city = d_all[in_city]
    d_supply = distances.loc[demand["section_id"], supply["facility_id"]].to_numpy()
    capacity = float(np.median(centres["capacity"]))
    points = _origins(by_section).to_crs("EPSG:4326")
    zone_names = by_section[["zone_id"]].merge(zones, on="zone_id", how="left")

    def evaluate(opened: np.ndarray) -> tuple[dict, np.ndarray, np.ndarray]:
        d = np.hstack([d_supply, d_all[:, opened]])
        s = np.concatenate([supply["capacity"].to_numpy(), np.full(len(opened), capacity)])
        access = METHODS[method](demand["population"], s, d, d0=d0, decay=DECAYS[decay])
        a = access.accessibility[in_city] * PER_POPULATION
        nearest = np.minimum(current, d_city[:, opened].min(axis=1)) if len(opened) else current
        ids, a_zone, p_zone = aggregate_to_zones(a, population, by_section["zone_id"])
        metrics = {
            "gini": round(weighted_gini(a, population), 4),
            "gini_zones": round(weighted_gini(a_zone, p_zone), 4),
            "zero_access_population": int(population[a == 0].sum()),
            "mean_nearest_m": round(float(np.average(nearest, weights=population)), 1),
        }
        return metrics, a, pd.Series(a_zone, index=ids)

    baseline, _, _ = evaluate(np.array([], dtype=int))
    summary: dict = {
        "indicator": indicator,
        "threshold_m": d0,
        "new_centre_capacity": capacity,
        "max_k": NEW_CENTRES_MAX,
        "candidates": len(by_section),
        "baseline": baseline,
        "models": {},
    }
    scenarios: dict = {
        "indicator": indicator,
        "sections": by_section["section_id"].tolist(),
        "zones": zones["zone_id"].tolist(),
        "models": {},
    }
    uncovered = current > d0

    def record(name: str, opened: np.ndarray, entry: dict) -> dict:
        """Evaluate a solution and store it in the summary and the scenarios."""
        metrics, a, a_zone = evaluate(opened)
        sites = [
            {
                "section_id": by_section["section_id"].iloc[c],
                "zone": zone_names["name"].iloc[c],
                "district": zone_names["district_name"].iloc[c],
                "lon": round(points.iloc[c].x, 6),
                "lat": round(points.iloc[c].y, 6),
                # Population with no centre within d0 that this site alone covers
                "covered_population": int(population[uncovered & (d_city[:, c] <= d0)].sum()),
            }
            for c in opened
        ]
        k = entry["k"]
        summary["models"].setdefault(name, []).append({**entry, **metrics, "sites": sites})
        scenarios["models"].setdefault(name, {})[str(k)] = {
            "sections": np.round(a, 3).tolist(),
            "zones": np.round(a_zone.reindex(zones["zone_id"]).to_numpy(), 3).tolist(),
        }
        return metrics

    for name, (exact, greedy, uses_threshold) in LOCATION_MODELS.items():
        extra = {"d0": d0} if uses_threshold else {}
        for k in range(1, NEW_CENTRES_MAX + 1):
            t0 = time.perf_counter()
            best = exact(population, current, d_city, k, **extra)
            t_exact = time.perf_counter() - t0
            t0 = time.perf_counter()
            fast = greedy(population, current, d_city, k, **extra)
            t_greedy = time.perf_counter() - t0
            gap = round(1 - fast.gain / best.gain, 5) if best.gain else 0.0
            metrics = record(
                name,
                best.opened,
                {
                    "k": k,
                    "opened": len(best.opened),
                    "gain": round(best.gain, 1),
                    "seconds": round(t_exact, 3),
                    "greedy": {
                        "gain": round(fast.gain, 1),
                        "gap": gap,
                        "seconds": round(t_greedy, 3),
                        "same_sites": set(fast.opened) == set(best.opened),
                    },
                },
            )
            log.info(
                "%s k=%d: gain %.0f (greedy gap %.2f%%), Gini %.3f, no access %d (%.1f s)",
                name,
                k,
                best.gain,
                100 * gap,
                metrics["gini"],
                metrics["zero_access_population"],
                t_exact,
            )

    # Equity objective (section 3.4, D26): heuristics, cached because they
    # take minutes. The objective is the same Gini as `evaluate` reports.
    expansion = ExpansionThreeStepFCA(
        demand["population"], supply["capacity"], d_supply, d_all, capacity, d0, DECAYS[decay]
    )

    def objective(opened: np.ndarray) -> float:
        return weighted_gini(expansion.accessibility(opened)[in_city], population)

    base = objective(np.array([], dtype=np.int64))
    key = _equity_key(demand["population"], supply["capacity"], d_supply, d_all, capacity, d0)
    solutions = _equity_solutions(
        objective, d_all.shape[1], processed / EQUITY_CACHE, key, refresh=refresh
    )
    for k, found in enumerate(solutions, start=1):
        best = min(("local_search", "annealing"), key=lambda m: found[m]["gini"])
        opened = np.array(found[best]["opened"], dtype=np.int64)
        gain = base - found[best]["gini"]
        greedy_gain = base - found["greedy"]["gini"]
        metrics = record(
            "equity",
            opened,
            {
                "k": k,
                "opened": len(opened),
                "gain": round(gain, 5),
                "seconds": round(
                    found["local_search"]["seconds"] + found["annealing"]["seconds"], 3
                ),
                "greedy": {
                    "gain": round(greedy_gain, 5),
                    "gap": round(1 - greedy_gain / gain, 5) if gain > 0 else 0.0,
                    "seconds": found["greedy"]["seconds"],
                    "same_sites": set(found["greedy"]["opened"]) == set(opened.tolist()),
                },
                "best_method": best,
                "methods": {
                    m: {f: v for f, v in found[m].items() if f != "opened"}
                    | {"same_sites": set(found[m]["opened"]) == set(opened.tolist())}
                    for m in ("greedy", "local_search", "annealing")
                },
            },
        )
        log.info(
            "equity k=%d: Gini %.4f (greedy %.4f, local search %.4f, annealing %.4f), no access %d",
            k,
            found[best]["gini"],
            found["greedy"]["gini"],
            found["local_search"]["gini"],
            found["annealing"]["gini"],
            metrics["zero_access_population"],
        )
    return summary, scenarios


def _equity_key(*inputs) -> str:
    """Fingerprint of everything the equity heuristics depend on."""
    digest = hashlib.sha256()
    for value in inputs:
        digest.update(np.ascontiguousarray(np.asarray(value, dtype=np.float64)).tobytes())
    settings = [EQUITY_VERSION, NEW_CENTRES_MAX, EQUITY_SEEDS, EQUITY_ANNEALING]
    digest.update(json.dumps(settings, sort_keys=True).encode())
    return digest.hexdigest()


def _equity_solutions(objective, m: int, path, key: str, *, refresh: bool) -> list[dict]:
    """Greedy, swap local search from the greedy solution and simulated
    annealing (best of EQUITY_SEEDS) for k = 1..NEW_CENTRES_MAX (section 3.4).
    Cached at `path` under `key`."""
    if path.exists() and not refresh:
        cached = json.loads(path.read_text("utf-8"))
        if cached.get("key") == key:
            return cached["solutions"]
    log.info("Equity objective: running the heuristics (a few minutes)…")
    t0 = time.perf_counter()
    greedy_runs = equity_greedy(objective, m, NEW_CENTRES_MAX)
    t_greedy = time.perf_counter() - t0
    # The greedy solutions are nested, so they come from one run; its time is
    # shared out by evaluations, which all cost the same.
    total = greedy_runs[-1].evaluations
    solutions = []
    for k, greedy_k in enumerate(greedy_runs, start=1):
        t0 = time.perf_counter()
        local = swap_local_search(objective, m, greedy_k.opened)
        t_local = time.perf_counter() - t0
        t0 = time.perf_counter()
        runs = [
            simulated_annealing(objective, m, k, seed=seed, **EQUITY_ANNEALING)
            for seed in EQUITY_SEEDS
        ]
        t_annealing = time.perf_counter() - t0
        annealing = min(runs, key=lambda r: r.value)
        solutions.append(
            {
                "greedy": {
                    "opened": greedy_k.opened.tolist(),
                    "gini": greedy_k.value,
                    "seconds": round(t_greedy * greedy_k.evaluations / total, 3),
                    "evaluations": greedy_k.evaluations,
                },
                "local_search": {
                    "opened": local.opened.tolist(),
                    "gini": local.value,
                    "seconds": round(t_local, 3),
                    "evaluations": local.evaluations,
                },
                "annealing": {
                    "opened": annealing.opened.tolist(),
                    "gini": annealing.value,
                    "seconds": round(t_annealing, 3),
                    "evaluations": sum(r.evaluations for r in runs),
                    "seeds": [r.value for r in runs],
                },
            }
        )
        log.info(
            "equity k=%d: greedy %.4f, local search %.4f (%.0f s), annealing %.4f (%.0f s)",
            k,
            greedy_k.value,
            local.value,
            t_local,
            annealing.value,
            t_annealing,
        )
    path.write_text(json.dumps({"key": key, "solutions": solutions}), "utf-8")
    return solutions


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


def _distance_profile(by_section: gpd.GeoDataFrame) -> dict:
    """Share of the population within each reference distance of its nearest
    and of its assigned centre, and population-weighted percentiles of both
    distances: the evidence behind the threshold (section 1.11, D29)."""
    population = by_section["population"].to_numpy(dtype=float)
    result = {}
    for column in ("nearest_centre_m", "assigned_centre_m"):
        if column not in by_section:
            continue
        d = by_section[column].to_numpy(dtype=float)
        order = np.argsort(d)
        cumulative = np.cumsum(population[order]) / population.sum()
        result[column] = {
            "within": {
                str(m): round(float(population[d <= m].sum() / population.sum()), 4)
                for m in DISTANCE_PROFILE_M
            },
            "percentiles": {
                str(q): round(float(d[order][np.searchsorted(cumulative, q / 100)]))
                for q in DISTANCE_PERCENTILES
            },
        }
    return result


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
        # sum_i P_i A_i (with the weighted demand for the age-weighted model,
        # section 1.10): the capacity that reaches the city's sections (section 1.3).
        "supply_reached": {
            c: round(float((_demand_of(by_section, c) * by_section[c]).sum() / PER_POPULATION), 2)
            for c in columns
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


def _demand_of(by_section: gpd.GeoDataFrame, column: str) -> pd.Series:
    """Demand behind an indicator: weighted population for the age-weighted
    model, population for the rest."""
    if column.startswith(f"access_{AGE_WEIGHTED_METHOD}_"):
        return by_section["weighted_population"]
    return by_section["population"]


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

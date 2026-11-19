"""End-to-end pipeline for one city and one resource (health centres for now).

    uv run python -m city_resources.pipeline madrid

Steps: download raw data -> normalize -> walking network -> distance matrix
-> 2SFCA accessibility and Gini -> GeoParquet (data/processed/<city>/) and
GeoJSON for the frontend (frontend/public/data/<city>/).

Every step reuses cached results, so re-running is cheap. Delete the
corresponding file (or pass --refresh) to recompute it.
"""

import argparse
import json
import logging
import time
from datetime import UTC, datetime

import geopandas as gpd
import numpy as np
import pandas as pd

from city_resources import network, paths
from city_resources.cities import load_city
from city_resources.models.accessibility import DECAYS, two_step_fca
from city_resources.models.inequality import weighted_gini
from city_resources.sources import get_adapter

log = logging.getLogger("pipeline")

# Network buffer around the city, so paths may leave the municipality briefly.
NETWORK_BUFFER_M = 2000
# Catchment thresholds (walking metres) and decays computed for sensitivity
# analysis (open question 3 in docs/metodologia.md).
THRESHOLDS_M = (1000, 1500, 2000)
DEFAULT_THRESHOLD_M = 1500
DEFAULT_DECAY = "gaussian"
# Accessibility is reported as facilities per 10,000 inhabitants.
PER_POPULATION = 10_000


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
    centres = adapter.load_health_centres(city, raw)
    zones.to_parquet(processed / "zones.parquet")
    centres.to_parquet(processed / "health_centres.parquet")
    log.info("%d zones, %d health centres", len(zones), len(centres))

    distances = _distances(city, zones, centres, raw, processed, refresh=refresh)
    result = _accessibility(zones, centres, distances)
    result.to_parquet(processed / "accessibility_health_centres.parquet")

    summary = _summary(city.name, result, len(centres))
    _export_web(result, centres, summary, web)
    log.info("Done. Gini (%s): %.3f", summary["default"], summary["gini"][summary["default"]])


def _origins(zones: gpd.GeoDataFrame) -> gpd.GeoSeries:
    """One representative point per zone: the centroid, or a point inside the
    polygon when the centroid falls outside it (open question 4)."""
    centroids = zones.geometry.centroid
    inside = centroids.within(zones.geometry)
    return centroids.where(inside, zones.geometry.representative_point())


def _distances(city, zones, centres, raw, processed, *, refresh: bool) -> pd.DataFrame:
    path = processed / "distances_health_centres.parquet"
    if path.exists() and not refresh:
        return pd.read_parquet(path)

    area = zones.union_all().buffer(NETWORK_BUFFER_M)
    log.info("Loading walking network (first run downloads it from OpenStreetMap)…")
    t0 = time.perf_counter()
    graph = network.load_walk_graph(area, city.metric_crs, raw / "osm_walk.graphml")
    log.info(
        "Network: %d nodes, %d edges (%.0f s)",
        graph.number_of_nodes(),
        graph.number_of_edges(),
        time.perf_counter() - t0,
    )

    t0 = time.perf_counter()
    matrix = network.distance_matrix(graph, _origins(zones), centres.geometry)
    log.info("Distance matrix %s computed in %.0f s", matrix.shape, time.perf_counter() - t0)
    distances = pd.DataFrame(matrix, index=zones["zone_id"], columns=centres["facility_id"])
    distances.to_parquet(path)
    return distances


def _accessibility(zones, centres, distances: pd.DataFrame) -> gpd.GeoDataFrame:
    d = distances.loc[zones["zone_id"], centres["facility_id"]].to_numpy()
    result = zones.copy()
    result["nearest_centre_m"] = d.min(axis=1)
    for decay_name, decay in DECAYS.items():
        for d0 in THRESHOLDS_M:
            res = two_step_fca(result["population"], centres["capacity"], d, d0=d0, decay=decay)
            result[_column(decay_name, d0)] = res.accessibility * PER_POPULATION
    return result


def _column(decay: str, d0: int) -> str:
    return f"access_{decay}_{d0}"


def _summary(city_name: str, result: gpd.GeoDataFrame, n_centres: int) -> dict:
    columns = [c for c in result.columns if c.startswith("access_")]
    return {
        "city": city_name,
        "resource": "health_centres",
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "zones": len(result),
        "facilities": n_centres,
        "population": int(result["population"].sum()),
        "population_date": str(result["population_date"].iloc[0]),
        "units": f"facilities per {PER_POPULATION:,} inhabitants",
        "default": _column(DEFAULT_DECAY, DEFAULT_THRESHOLD_M),
        "indicators": columns,
        "gini": {c: round(weighted_gini(result[c], result["population"]), 4) for c in columns},
        "zero_access_population": {
            c: int(result.loc[result[c] == 0, "population"].sum()) for c in columns
        },
    }


def _export_web(result, centres, summary: dict, web) -> None:
    zones_web = result.to_crs("EPSG:4326")
    zones_web["nearest_centre_m"] = zones_web["nearest_centre_m"].replace(np.inf, None)
    # Round to keep files small: ~1 m precision is plenty for display.
    zones_web.geometry = zones_web.geometry.set_precision(1e-5)
    zones_web.to_file(web / "zones_health_centres.geojson", driver="GeoJSON")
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

"""Adapter for Madrid open data (datos.madrid.es / geoportal.madrid.es).

Turns the raw files into the common schema used by the rest of the pipeline
(see `city_resources.sources.schema`). Quirks of each source are documented
in docs/datos.md.
"""

import zipfile
from pathlib import Path

import geopandas as gpd
import pandas as pd

from city_resources.cities import CityConfig
from city_resources.sources.download import download

HEALTH_CENTRE_TYPE = "/contenido/entidadesYorganismos/CentrosAtencionMedica/CentrosSalud"


def fetch(city: CityConfig, raw_dir: Path, *, force: bool = False) -> None:
    """Download every raw file of the city into `raw_dir`."""
    for source in city.sources.values():
        download(source.url, raw_dir / source.file, force=force)


def load_zones(city: CityConfig, raw_dir: Path) -> gpd.GeoDataFrame:
    """Neighbourhoods (barrios) with their population.

    Columns: zone_id, name, district_id, district_name, population,
    population_date, geometry (metric CRS).
    """
    zip_path = raw_dir / city.sources["neighbourhoods"].file
    shp_dir = raw_dir / "neighbourhoods"
    with zipfile.ZipFile(zip_path) as archive:
        archive.extractall(shp_dir)
    shp = next(shp_dir.rglob("*.shp"))
    # Only codes and geometry are taken from the shapefile: its text attributes
    # have broken encoding (mixed bytes, .cpg claims UTF-8). Names come from the
    # population file, which is clean UTF-8.
    zones = gpd.read_file(shp, columns=["COD_BAR"], encoding="latin1").to_crs(city.metric_crs)
    zones = gpd.GeoDataFrame(
        # Codes are zero-padded here ("011") but not in the population file ("11").
        {"zone_id": zones["COD_BAR"].astype(int).astype(str)},
        geometry=zones.geometry,
        crs=zones.crs,
    )

    population = _load_population(raw_dir / city.sources["population"].file)
    zones = zones.merge(population, on="zone_id", how="left", validate="one_to_one")
    missing = zones.loc[zones["population"].isna(), "zone_id"].tolist()
    if missing:
        raise ValueError(f"Neighbourhoods without population: {missing}")
    zones["population"] = zones["population"].astype(int)
    columns = ["zone_id", "name", "district_id", "district_name", "population", "population_date"]
    return (
        zones[[*columns, "geometry"]]
        .sort_values("zone_id", key=lambda s: s.astype(int))
        .reset_index(drop=True)
    )


def _load_population(path: Path) -> pd.DataFrame:
    """Latest population per neighbourhood (padrón at 1 January)."""
    df = pd.read_csv(path, sep=";", encoding="utf-8-sig", thousands=".")
    # Dates come as text ("1 de enero de 2026"); the year is the last token.
    df["year"] = df["fecha"].str.extract(r"(\d{4})\s*$", expand=False).astype(int)
    latest = df[df["year"] == df["year"].max()]
    return pd.DataFrame(
        {
            "zone_id": latest["cod_barrio"].astype(int).astype(str),
            "name": latest["barrio"].str.strip(),
            "district_id": latest["cod_distrito"].astype(int).astype(str),
            "district_name": latest["distrito"].str.strip(),
            "population": latest["num_personas"],
            "population_date": latest["year"].astype(str) + "-01-01",
        }
    )


def load_health_centres(city: CityConfig, raw_dir: Path) -> gpd.GeoDataFrame:
    """Public primary care health centres.

    Columns: facility_id, name, kind, capacity, geometry (metric CRS).
    """
    df = pd.read_csv(raw_dir / city.sources["health_centres"].file, sep=";", encoding="cp1252")
    # The "CentrosSalud" category also contains a few specialist centres;
    # keep only actual primary care centres.
    is_centre = (df["TIPO"] == HEALTH_CENTRE_TYPE) & df["NOMBRE"].str.contains(
        "Centro de Salud", case=False, na=False
    )
    df = df[is_centre & df["LATITUD"].notna() & df["LONGITUD"].notna()]
    centres = gpd.GeoDataFrame(
        {
            "facility_id": df["PK"].astype(str),
            "name": df["NOMBRE"].str.strip(),
            "kind": "health_centre",
            # No capacity data yet (open question 2 in docs/metodologia.md).
            "capacity": 1.0,
        },
        geometry=gpd.points_from_xy(df["LONGITUD"], df["LATITUD"]),
        crs="EPSG:4326",
    ).to_crs(city.metric_crs)
    return centres.drop_duplicates("facility_id").reset_index(drop=True)

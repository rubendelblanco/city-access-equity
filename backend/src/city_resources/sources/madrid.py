"""Adapter for Madrid open data (datos.madrid.es / geoportal.madrid.es).

Turns the raw files into the common schema used by the rest of the pipeline
(see `city_resources.sources`). Quirks of each source are documented in
docs/datos.md.
"""

import zipfile
from pathlib import Path

import geopandas as gpd
import pandas as pd

from city_resources.cities import CityConfig
from city_resources.sources.download import download

HEALTH_CENTRE_TYPE = "/contenido/entidadesYorganismos/CentrosAtencionMedica/CentrosSalud"
POPULATION_COLUMNS = [
    "ESPANOLESHOMBRES",
    "ESPANOLESMUJERES",
    "EXTRANJEROSHOMBRES",
    "EXTRANJEROSMUJERES",
]


def fetch(city: CityConfig, raw_dir: Path, *, force: bool = False) -> None:
    """Download every raw file of the city into `raw_dir`."""
    for source in city.sources.values():
        download(source.url, raw_dir / source.file, force=force)


def load_zones(city: CityConfig, raw_dir: Path) -> gpd.GeoDataFrame:
    """Neighbourhoods (barrios).

    Columns: zone_id, name, district_id, district_name, geometry (metric CRS).
    """
    zones = _read_zipped_shapefile(raw_dir / city.sources["neighbourhoods"].file, city)
    zones = gpd.GeoDataFrame(
        # Codes are zero-padded here ("011") but not in the names file ("11").
        {"zone_id": zones["COD_BAR"].astype(int).astype(str)},
        geometry=zones.geometry,
        crs=zones.crs,
    )
    names = _load_zone_names(raw_dir / city.sources["neighbourhood_names"].file)
    zones = zones.merge(names, on="zone_id", how="left", validate="one_to_one")
    missing = zones.loc[zones["name"].isna(), "zone_id"].tolist()
    if missing:
        raise ValueError(f"Neighbourhoods without a name: {missing}")
    columns = ["zone_id", "name", "district_id", "district_name"]
    return (
        zones[[*columns, "geometry"]]
        .sort_values("zone_id", key=lambda s: s.astype(int))
        .reset_index(drop=True)
    )


def load_sections(city: CityConfig, raw_dir: Path) -> gpd.GeoDataFrame:
    """Census sections (secciones censales), the demand units (D15).

    Columns: section_id, zone_id, population, population_date, geometry
    (metric CRS). Every section lies inside exactly one neighbourhood.
    """
    sections = _read_zipped_shapefile(raw_dir / city.sources["sections"].file, city)
    sections = gpd.GeoDataFrame(
        {
            "section_id": sections["COD_SECCIO"].astype(int).astype(str),
            # Same code as the neighbourhood shapefile once the padding is removed.
            "zone_id": sections["COD_BAR"].astype(int).astype(str),
        },
        geometry=sections.geometry,
        crs=sections.crs,
    )
    population = _load_section_population(raw_dir / city.sources["section_population"].file)
    sections = sections.merge(population, on="section_id", how="left", validate="one_to_one")
    missing = sections.loc[sections["population"].isna(), "section_id"].tolist()
    if missing:
        raise ValueError(f"Census sections without population: {missing}")
    sections["population"] = sections["population"].astype(int)
    return (
        sections[["section_id", "zone_id", "population", "population_date", "geometry"]]
        .sort_values("section_id", key=lambda s: s.astype(int))
        .reset_index(drop=True)
    )


def _read_zipped_shapefile(zip_path: Path, city: CityConfig) -> gpd.GeoDataFrame:
    # Text attributes of the geoportal shapefiles have broken encoding (mixed
    # bytes, .cpg claims UTF-8), so callers only use codes and geometry.
    target = zip_path.with_suffix("")
    with zipfile.ZipFile(zip_path) as archive:
        archive.extractall(target)
    shp = next(target.rglob("*.shp"))
    return gpd.read_file(shp, encoding="latin1").to_crs(city.metric_crs)


def _load_zone_names(path: Path) -> pd.DataFrame:
    """Neighbourhood and district names, from the yearly population file."""
    df = pd.read_csv(path, sep=";", encoding="utf-8-sig", thousands=".")
    # Dates come as text ("1 de enero de 2026"); the year is the last token.
    year = df["fecha"].str.extract(r"(\d{4})\s*$", expand=False).astype(int)
    latest = df[year == year.max()]
    return pd.DataFrame(
        {
            "zone_id": latest["cod_barrio"].astype(int).astype(str),
            "name": latest["barrio"].str.strip(),
            "district_id": latest["cod_distrito"].astype(int).astype(str),
            "district_name": latest["distrito"].str.strip(),
        }
    )


def _load_section_population(path: Path) -> pd.DataFrame:
    """Population per census section from the monthly padrón (one row per age)."""
    df = pd.read_csv(path, sep=";", encoding="utf-8-sig")
    df["population"] = df[POPULATION_COLUMNS].sum(axis=1)
    dates = df["FX_DATOS_INI"].unique()
    if len(dates) != 1:
        raise ValueError(f"Expected a single padrón date, got {list(dates)}")
    # A few sections have rows under more than one neighbourhood code; the
    # neighbourhood is taken from the section geometry, so sum them all.
    population = df.groupby("COD_DIST_SECCION")["population"].sum()
    return pd.DataFrame(
        {
            "section_id": population.index.astype(int).astype(str),
            "population": population.to_numpy(),
            "population_date": str(dates[0]),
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

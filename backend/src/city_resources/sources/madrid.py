"""Adapter for Madrid open data (datos.madrid.es / geoportal.madrid.es).

Turns the raw files into the common schema used by the rest of the pipeline
(see `city_resources.sources`). Quirks of each source are documented in
docs/datos.md.
"""

import re
import unicodedata
import zipfile
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pdfplumber

from city_resources.cities import CityConfig
from city_resources.sources.download import download

HEALTH_CENTRE_TYPE = "/contenido/entidadesYorganismos/CentrosAtencionMedica/CentrosSalud"
# Staffing template (SERMAS): marker of the per-centre table and its columns.
STAFFING_TABLE_MARKER = "PLAZAS ESTATUTARIAS EN CENTRO DE SALUD"
STAFFING_COLUMNS = [
    "family_doctors",
    "paediatricians",
    "nurses",
    "community_nurses",
    "admin_staff",
    "nursing_assistants",
    "porters",
]
# Municipal centre name -> staffing template name, where normalization is not
# enough (docs/datos.md).
STAFFING_NAME_ALIASES = {
    "Centro de Salud Arroyo Medialegua": "C.S. ARROYO DE LA MEDIA LEGUA",
    "Centro de Salud Benita Ávila": "C.S. BENITA DE AVILA",
    "Centro de Salud Ciudad de los Periodistas": "C.S. CIUDAD PERIODISTAS",
    "Centro de Salud Nuestra Señora de Fátima": "C.S. NTRA. SRA. DE FATIMA",
    "Centro de Salud Valdezarza-Sur": "C.S. VALDEZARZA",
}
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

    Columns: facility_id, name, kind, capacity, family_doctors, paediatricians,
    nurses, geometry (metric CRS). Capacity is family doctors plus
    paediatricians from the SERMAS staffing template (D17).
    """
    df = pd.read_csv(raw_dir / city.sources["health_centres"].file, sep=";", encoding="cp1252")
    # The "CentrosSalud" category also contains a few specialist centres;
    # keep only actual primary care centres.
    is_centre = (df["TIPO"] == HEALTH_CENTRE_TYPE) & df["NOMBRE"].str.contains(
        "Centro de Salud", case=False, na=False
    )
    df = df[is_centre & df["LATITUD"].notna() & df["LONGITUD"].notna()]
    # The same centre can appear twice (same name and address, one record
    # without neighbourhood and geocoded elsewhere). Keep the complete one.
    df = (
        df.assign(_key=df["NOMBRE"].map(_normalize_name), _complete=df["BARRIO"].notna())
        .sort_values("_complete", ascending=False, kind="stable")
        .drop_duplicates(["_key", "NOMBRE-VIA", "NUM"])
        .sort_index()
    )
    centres = gpd.GeoDataFrame(
        {
            "facility_id": df["PK"].astype(str),
            "name": df["NOMBRE"].str.strip(),
            "kind": "health_centre",
        },
        geometry=gpd.points_from_xy(df["LONGITUD"], df["LATITUD"]),
        crs="EPSG:4326",
    ).to_crs(city.metric_crs)
    centres = centres.drop_duplicates("facility_id").reset_index(drop=True)

    staffing = _load_staffing(raw_dir / city.sources["health_centre_staffing"].file)
    centres["staffing_key"] = centres["name"].map(
        lambda n: _normalize_name(STAFFING_NAME_ALIASES.get(n, n))
    )
    centres = centres.merge(
        staffing, left_on="staffing_key", right_index=True, how="left", validate="one_to_one"
    )
    missing = centres.loc[centres["family_doctors"].isna(), "name"].tolist()
    if missing:
        raise ValueError(f"Health centres not found in the staffing template: {missing}")
    centres[["family_doctors", "paediatricians", "nurses"]] = centres[
        ["family_doctors", "paediatricians", "nurses"]
    ].astype(int)
    centres["capacity"] = (centres["family_doctors"] + centres["paediatricians"]).astype(float)
    columns = ["facility_id", "name", "kind", "capacity", "family_doctors", "paediatricians"]
    return centres[[*columns, "nurses", "geometry"]]


def _load_staffing(path: Path) -> pd.DataFrame:
    """Staffed positions per health centre from the SERMAS staffing template PDF,
    indexed by normalized centre name."""
    rows = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            if STAFFING_TABLE_MARKER not in (page.extract_text() or ""):
                continue
            for table in page.extract_tables():
                rows.extend(table)
    return parse_staffing_rows(rows)


def parse_staffing_rows(rows: list[list[str | None]]) -> pd.DataFrame:
    """Turn the raw table rows into one row per centre.

    Each centre row is [area, "C.S. <NAME>", <one cell per STAFFING_COLUMNS>].
    Header rows are skipped; empty cells mean no positions (0).
    """
    centres = [r for r in rows if r and len(r) > 1 and str(r[1] or "").startswith("C.S.")]
    width = 2 + len(STAFFING_COLUMNS)
    if any(len(r) != width for r in centres):
        raise ValueError(f"Unexpected staffing table layout: expected {width} columns")
    df = pd.DataFrame([r[1:] for r in centres], columns=["name", *STAFFING_COLUMNS])
    counts = df[STAFFING_COLUMNS].replace({"": None}).apply(pd.to_numeric).fillna(0).astype(int)
    result = counts.set_index(df["name"].map(_normalize_name))
    if result.index.duplicated().any():
        raise ValueError("Duplicated centre names in the staffing template")
    return result


def _normalize_name(name: str) -> str:
    """Lower case, no accents, no "Centro de Salud"/"C.S." prefix, letters and digits only."""
    name = unicodedata.normalize("NFKD", name.lower()).encode("ascii", "ignore").decode()
    name = re.sub(r"^(c\.s\.|centro de salud)\s*", "", name)
    return re.sub(r"[^a-z0-9]", "", name)

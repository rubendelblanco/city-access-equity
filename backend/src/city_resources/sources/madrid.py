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
# Municipal centre name -> Observatorio name, where normalization is not enough.
# Butarque is not in the Observatorio (docs/datos.md).
ASSIGNED_POPULATION_NAME_ALIASES = {
    "Centro de Salud Artilleros": "C.S. Vicálvaro-Artilleros",
    "Centro de Salud Benita Ávila": "C.S. Benita de Ávila",
    "Centro de Salud Ciudad de los Periodistas": "C.S. Ciudad Periodistas",
    "Centro de Salud Doctor Castroviejo": "C.S. Dr. Castroviejo",
    "Centro de Salud Valdezarza-Sur": "C.S. Valdezarza",
}
# Observatorio de Resultados (SERMAS): age bands that add up to the assigned
# population of a centre (">= 75" is already inside ">= 65"), D19.
ASSIGNED_POPULATION_SECTION = "Datos generales"
ASSIGNED_POPULATION_BANDS = [
    "Población asignada 0-2 años",
    "Población asignada 3-6 años",
    "Población asignada 7-13 años",
    "Población asignada 14-64 años",
    "Población asignada igual o mayor de 65 años",
]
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
    nurses, assigned_population, geometry (metric CRS). Capacity is family
    doctors plus paediatricians from the SERMAS staffing template (D17); the
    assigned population comes from the SERMAS Observatorio (D19) and is NaN
    where missing.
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

    assigned = _load_assigned_population(
        raw_dir / city.sources["health_centre_assigned_population"].file
    )
    keys = centres["name"].map(
        lambda n: _normalize_name(ASSIGNED_POPULATION_NAME_ALIASES.get(n, n))
    )
    # Float, so that centres missing from the Observatorio stay as NaN.
    centres["assigned_population"] = keys.map(assigned).astype(float)
    columns = ["facility_id", "name", "kind", "capacity", "family_doctors", "paediatricians"]
    return centres[[*columns, "nurses", "assigned_population", "geometry"]]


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


def _load_assigned_population(path: Path) -> pd.Series:
    """Assigned population per centre (sum of the age bands), indexed by
    normalized centre name."""
    # Values are text: other indicators carry percentages ("77,23%"), so only
    # the age band rows are converted. Counts use "." as thousands separator.
    df = pd.read_csv(path, sep=";", encoding="cp1252", dtype=str)
    # The value column is named after the year ("Resultado 2025").
    value = next(c for c in df.columns if c.startswith("Resultado"))
    bands = df[
        (df["Apartado"] == ASSIGNED_POPULATION_SECTION)
        & df["Indicador"].isin(ASSIGNED_POPULATION_BANDS)
    ].copy()
    counts = bands.groupby("Centro de Salud")["Indicador"].nunique()
    incomplete = counts[counts != len(ASSIGNED_POPULATION_BANDS)].index.tolist()
    if incomplete:
        raise ValueError(f"Centres without every assigned population band: {incomplete}")
    if not bands[value].str.fullmatch(r"\d{1,3}(\.\d{3})*").all():
        raise ValueError("Unexpected number format in the assigned population")
    bands[value] = bands[value].str.replace(".", "", regex=False).astype(int)
    totals = bands.groupby("Centro de Salud")[value].sum()
    totals.index = totals.index.map(_normalize_name)
    if totals.index.duplicated().any():
        raise ValueError("Duplicated centre names in the Observatorio file")
    return totals


def _normalize_name(name: str) -> str:
    """Lower case, no accents, no "Centro de Salud"/"C.S." prefix, letters and digits only."""
    name = unicodedata.normalize("NFKD", name.lower()).encode("ascii", "ignore").decode()
    name = re.sub(r"^(c\.s\.|centro de salud)\s*", "", name)
    return re.sub(r"[^a-z0-9]", "", name)

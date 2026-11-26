"""Adapter for Madrid open data (datos.madrid.es / geoportal.madrid.es).

Turns the raw files into the common schema used by the rest of the pipeline
(see `city_resources.sources`). Quirks of each source are documented in
docs/datos.md.
"""

import logging
import re
import unicodedata
import zipfile
from importlib import resources
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pdfplumber
from shapely.geometry.base import BaseGeometry

from city_resources.cities import CityConfig
from city_resources.sources import ine
from city_resources.sources.download import download

log = logging.getLogger(__name__)
# INE code of the municipality, used to pick it out of province-wide INE tables.
INE_MUNICIPALITY_CODE = "28079"
# Income per census section (INE ADRH, D22): output column -> INE indicator.
# The first one is the main measure, the second a robustness check.
SECTION_INCOME_MEASURES = {
    "income_median_equivalised": "Mediana de la renta por unidad de consumo",
    "income_net_mean_per_person": "Renta neta media por persona",
}
# INE demographic indicator with the population of each census section, used
# for the sections outside the city (D24).
SECTION_POPULATION_INDICATOR = "Población"
# Regional health registry (D24): public primary care centres are this type
# under this functional dependency (the SERMAS).
REGISTRY_CENTRE_TYPE = "Centro de salud"
REGISTRY_PUBLIC_DEPENDENCY = "Servicios o Institutos de Salud de las CC.AA"
REGISTRY_CRS = "EPSG:25830"
# Hand-built table: registry centre outside the city -> staffing template name
# (docs/datos.md, D24). An empty name means the centre is left out.
NEIGHBOUR_CENTRES_TABLE = "madrid_neighbour_centres.csv"
NEIGHBOUR_CENTRE_EVIDENCE = {
    "zone",
    "osm",
    "zone+osm",
    "osm+population",
    "address",
    "elimination",
    "excluded",
}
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
ASSIGNED_COLUMNS = [
    "assigned_population",
    "assigned_children",
    "assigned_adults",
    "assigned_older",
]
# The same bands grouped as the age-weighted demand needs them (section 1.10, D27).
ASSIGNED_POPULATION_GROUPS = {
    "Población asignada 0-2 años": "children",
    "Población asignada 3-6 años": "children",
    "Población asignada 7-13 años": "children",
    "Población asignada 14-64 años": "adults",
    "Población asignada igual o mayor de 65 años": "older",
}
# Yearly visits per centre, used to estimate the visit rate of each age group (D27).
VISIT_INDICATORS = {
    "Número de consultas totales en el año Pediatría": "paediatric_visits",
    "Número de consultas totales en el año Medicina de familia": "family_visits",
}
# INE section indicators giving the age structure of the neighbouring sections (D27).
SECTION_AGE_SHARE_INDICATORS = {
    "share_under_18": "Porcentaje de población menor de 18 años",
    "share_65_plus": "Porcentaje de población de 65 y más años",
}
# Hand-built table: which health centre serves each zona básica de salud
# (docs/datos.md, D21). Lives next to the city configuration.
HEALTH_ZONES_TABLE = "madrid_health_zones.csv"
HEALTH_ZONE_EVIDENCE = {"name", "location", "population", "unresolved"}
HEALTH_ZONE_CONFIDENCE = {"high", "medium", "low", ""}
POPULATION_COLUMNS = [
    "ESPANOLESHOMBRES",
    "ESPANOLESMUJERES",
    "EXTRANJEROSHOMBRES",
    "EXTRANJEROSMUJERES",
]

# Last age band of the padrón, which groups everybody aged 100 or more.
PADRON_LAST_AGE_BAND = "100 o +"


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


def load_health_zones(
    city: CityConfig, raw_dir: Path, centres: gpd.GeoDataFrame
) -> tuple[gpd.GeoDataFrame, pd.DataFrame]:
    """Zonas básicas de salud that cover the city, and the centre serving each one (D21).

    Returns (zones, links):
    - zones: zone_code, zone_name, population (padrón in the file), geometry
      (metric CRS), only the zones that overlap the city;
    - links: zone_code, facility_id, evidence, confidence, one row per zone and
      serving centre. A zone may be served by several centres, a centre may serve
      several zones, and unresolved zones have no row.
    """
    zones = _read_zipped_shapefile(
        raw_dir / city.sources["health_zones"].file, city, encoding="utf-8"
    )
    zones = gpd.GeoDataFrame(
        {
            "zone_code": zones["codigo_geo"].astype(str),
            "zone_name": zones["zona_basic"].str.strip(),
            "population": zones["pob_pad19"].astype(int),
        },
        geometry=zones.geometry,
        crs=zones.crs,
    )
    table = read_health_zone_table()
    zones = zones[zones["zone_code"].isin(table["zone_code"])].reset_index(drop=True)
    missing_zones = set(table["zone_code"]) - set(zones["zone_code"])
    if missing_zones:
        raise ValueError(f"Health zones in the table but not in the boundaries: {missing_zones}")
    names = dict(zip(zones["zone_code"], zones["zone_name"], strict=True))
    wrong = table[table["zone_code"].map(names) != table["zone_name"]]
    if not wrong.empty:
        raise ValueError(
            f"Health zone names do not match the boundaries: {wrong['zone_code'].tolist()}"
        )

    linked = table[table["evidence"] != "unresolved"]
    ids = dict(zip(centres["name"], centres["facility_id"], strict=True))
    unknown = sorted(set(linked["centre_name"]) - set(ids))
    if unknown:
        raise ValueError(f"Centres in the health zone table not found: {unknown}")
    unlinked = sorted(set(ids) - set(linked["centre_name"]))
    if unlinked:
        raise ValueError(f"Centres without a health zone: {unlinked}")
    links = linked.assign(facility_id=linked["centre_name"].map(ids))
    return zones, links[["zone_code", "facility_id", "evidence", "confidence"]].reset_index(
        drop=True
    )


def read_health_zone_table() -> pd.DataFrame:
    """The hand-built zone -> centre table, with its format checked."""
    path = resources.files("city_resources.cities") / HEALTH_ZONES_TABLE
    table = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")
    columns = ["zone_code", "zone_name", "centre_name", "evidence", "confidence", "note"]
    if list(table.columns) != columns:
        raise ValueError(f"Health zone table must have columns {columns}")
    if not table["evidence"].isin(HEALTH_ZONE_EVIDENCE).all():
        raise ValueError("Unknown evidence value in the health zone table")
    if not table["confidence"].isin(HEALTH_ZONE_CONFIDENCE).all():
        raise ValueError("Unknown confidence value in the health zone table")
    unresolved = table["evidence"] == "unresolved"
    if (table.loc[unresolved, "centre_name"] != "").any() or (
        table.loc[~unresolved, "centre_name"] == ""
    ).any():
        raise ValueError("Only unresolved zones may (and must) have no centre")
    if table.duplicated(["zone_code", "centre_name"]).any():
        raise ValueError("Duplicated zone and centre pair in the health zone table")
    return table


def _read_zipped_shapefile(
    zip_path: Path, city: CityConfig, *, encoding: str = "latin1"
) -> gpd.GeoDataFrame:
    # Text attributes of the geoportal shapefiles have broken encoding (mixed
    # bytes, .cpg claims UTF-8), so callers only use codes and geometry. Other
    # shapefiles pass their real encoding.
    target = zip_path.with_suffix("")
    with zipfile.ZipFile(zip_path) as archive:
        archive.extractall(target)
    shp = next(target.rglob("*.shp"))
    return gpd.read_file(shp, encoding=encoding).to_crs(city.metric_crs)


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
    # neighbourhood is taken from the section geometry, so sum them all. Rows
    # without a section (a handful of people, docs/datos.md) are left out.
    population = df.groupby("COD_DIST_SECCION")["population"].sum()
    return pd.DataFrame(
        {
            "section_id": population.index.astype(int).astype(str),
            "population": population.to_numpy(),
            "population_date": str(dates[0]),
        }
    )


def load_section_age(city: CityConfig, raw_dir: Path) -> pd.DataFrame:
    """Population per census section and single year of age, from the padrón (D23).

    Columns: section_id, age (years; the padrón's last band, "100 o +", is
    100), population. Sums to the section population of `load_sections`.
    """
    df = pd.read_csv(
        raw_dir / city.sources["section_population"].file,
        sep=";",
        encoding="utf-8-sig",
        usecols=["COD_DIST_SECCION", "COD_EDAD_INT", *POPULATION_COLUMNS],
        dtype={"COD_EDAD_INT": str},
    )
    # A handful of people have no census section (docs/datos.md); like in
    # `_load_section_population`, they are left out.
    df = df[df["COD_DIST_SECCION"].notna()]
    age = df["COD_EDAD_INT"].str.strip().replace({PADRON_LAST_AGE_BAND: "100"})
    if not age.str.fullmatch(r"\d{1,3}").all():
        raise ValueError(f"Unexpected padrón ages: {sorted(age[~age.str.isdigit()].unique())}")
    df = df.assign(
        section_id=df["COD_DIST_SECCION"].astype(int).astype(str),
        age=age.astype(int),
        population=df[POPULATION_COLUMNS].sum(axis=1),
    )
    return df.groupby(["section_id", "age"], as_index=False)["population"].sum()


def load_section_income(
    city: CityConfig, raw_dir: Path, sections: gpd.GeoDataFrame
) -> tuple[pd.DataFrame, int]:
    """Income per census section (INE income atlas, D22) and its reference year.

    Columns: section_id plus one column per measure in SECTION_INCOME_MEASURES
    (euros per year). Uses the latest year with data for every section.
    """
    # The INE code is municipality + district + section, zero-padded
    # ("2807901001"); ours is district + section without padding ("1001").
    codes = INE_MUNICIPALITY_CODE + sections["section_id"].str.zfill(5)
    income, year = ine.read_section_atlas(
        raw_dir / city.sources["section_income"].file, codes, SECTION_INCOME_MEASURES
    )
    income.insert(0, "section_id", sections["section_id"].to_numpy())
    return income.drop(columns="section_code"), year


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
    for column in ASSIGNED_COLUMNS:
        centres[column] = keys.map(assigned[column]).astype(float)
    columns = ["facility_id", "name", "kind", "capacity", "family_doctors", "paediatricians"]
    return centres[[*columns, "nurses", *ASSIGNED_COLUMNS, "geometry"]]


def load_neighbour_centres(
    city: CityConfig, raw_dir: Path, boundary: BaseGeometry, max_distance_m: float
) -> gpd.GeoDataFrame:
    """Public primary care centres outside the city, less than `max_distance_m`
    in a straight line from its `boundary` (metric CRS), for the edge effect
    (D24, section 1.9).

    Same columns as `load_health_centres`. `facility_id` is the regional
    registry number and `assigned_population` is NaN: validation only uses the
    city's centres. Raises if a centre in the band is not in the hand-built table.
    """
    df = pd.read_csv(
        raw_dir / city.sources["health_registry"].file,
        sep=";",
        dtype=str,
        encoding="utf-8-sig",
    )
    df = df[
        (df["centro_tipo"] == REGISTRY_CENTRE_TYPE)
        & (df["dependecia_funcional"] == REGISTRY_PUBLIC_DEPENDENCY)
        # The city's own centres come from the municipal file.
        & (df["municipio_nombre"] != city.name)
    ]
    # The registry has one row per service a centre offers.
    df = df.drop_duplicates("centro_nro_registro")
    located = df["localizacion_coordenada_x"].notna() & df["localizacion_coordenada_y"].notna()
    if not located.all():
        unlocated = df.loc[~located, ["centro_nro_registro", "municipio_nombre"]]
        log.warning(
            "Registry centres without coordinates, left out: %s",
            ", ".join(f"{r} ({m})" for r, m in unlocated.itertuples(index=False)),
        )
    df = df[located]
    points = gpd.GeoSeries(
        gpd.points_from_xy(
            df["localizacion_coordenada_x"].astype(float),
            df["localizacion_coordenada_y"].astype(float),
        ),
        index=df.index,
        crs=REGISTRY_CRS,
    ).to_crs(city.metric_crs)
    in_band = ~points.within(boundary) & (points.distance(boundary) <= max_distance_m)
    df, points = df[in_band], points[in_band]

    table = read_neighbour_centre_table()
    missing = sorted(set(df["centro_nro_registro"]) - set(table["registry_id"]))
    if missing:
        raise ValueError(f"Registry centres near the city missing from the table: {missing}")
    stale = sorted(set(table["registry_id"]) - set(df["centro_nro_registro"]))
    if stale:
        log.warning("Rows of the neighbour centre table outside the band: %s", stale)

    table = table[table["evidence"] != "excluded"].set_index("registry_id")
    keep = df["centro_nro_registro"].isin(table.index)
    df, points = df[keep], points[keep]
    staffing_name = df["centro_nro_registro"].map(table["staffing_name"])
    centres = gpd.GeoDataFrame(
        {
            "facility_id": df["centro_nro_registro"].to_numpy(),
            "name": (staffing_name + " (" + df["municipio_nombre"] + ")").to_numpy(),
            "kind": "health_centre",
            "staffing_key": staffing_name.map(_normalize_name).to_numpy(),
        },
        geometry=points.to_numpy(),
        crs=city.metric_crs,
    )
    staffing = _load_staffing(raw_dir / city.sources["health_centre_staffing"].file)
    centres = centres.merge(
        staffing, left_on="staffing_key", right_index=True, how="left", validate="one_to_one"
    )
    missing = centres.loc[centres["family_doctors"].isna(), "name"].tolist()
    if missing:
        raise ValueError(f"Neighbour centres not found in the staffing template: {missing}")
    counts = ["family_doctors", "paediatricians", "nurses"]
    centres[counts] = centres[counts].astype(int)
    centres["capacity"] = (centres["family_doctors"] + centres["paediatricians"]).astype(float)
    for column in ASSIGNED_COLUMNS:
        centres[column] = np.nan
    columns = ["facility_id", "name", "kind", "capacity", "family_doctors", "paediatricians"]
    return (
        centres[[*columns, "nurses", *ASSIGNED_COLUMNS, "geometry"]]
        .sort_values("facility_id")
        .reset_index(drop=True)
    )


def read_neighbour_centre_table() -> pd.DataFrame:
    """The hand-built registry centre -> staffing name table, with its format checked."""
    path = resources.files("city_resources.cities") / NEIGHBOUR_CENTRES_TABLE
    table = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")
    columns = [
        "registry_id",
        "municipality",
        "address",
        "staffing_name",
        "evidence",
        "confidence",
        "note",
    ]
    if list(table.columns) != columns:
        raise ValueError(f"Neighbour centre table must have columns {columns}")
    if not table["evidence"].isin(NEIGHBOUR_CENTRE_EVIDENCE).all():
        raise ValueError("Unknown evidence value in the neighbour centre table")
    if not table["confidence"].isin(HEALTH_ZONE_CONFIDENCE - {""}).all():
        raise ValueError("Unknown confidence value in the neighbour centre table")
    excluded = table["evidence"] == "excluded"
    if (table.loc[excluded, "staffing_name"] != "").any() or (
        table.loc[~excluded, "staffing_name"] == ""
    ).any():
        raise ValueError("Only excluded centres may (and must) have no staffing name")
    named = table.loc[~excluded, "staffing_name"].map(_normalize_name)
    if table["registry_id"].duplicated().any() or named.duplicated().any():
        raise ValueError("Duplicated centre in the neighbour centre table")
    return table


def load_neighbour_sections(
    city: CityConfig, raw_dir: Path, boundary: BaseGeometry, max_distance_m: float
) -> gpd.GeoDataFrame:
    """Census sections outside the city that reach within `max_distance_m` of
    its `boundary` (metric CRS), with their population, for the edge effect
    (D24, section 1.9). The caller picks the ones whose demand point is in the band.

    Columns: section_id (full INE code), municipality_name, population,
    population_date, share_under_18 and share_65_plus (fractions, for the
    age-weighted demand of section 1.10), geometry (metric CRS). Boundaries
    and population are from the same year, so that the codes match.
    """
    area = boundary.buffer(max_distance_m)
    sections, year = ine.read_census_sections(
        raw_dir / city.sources["census_sections_ine"].file, area, city.metric_crs
    )
    sections = sections[
        ~sections["section_code"].str.startswith(INE_MUNICIPALITY_CODE) & sections.intersects(area)
    ].reset_index(drop=True)
    population, _ = ine.read_section_atlas(
        raw_dir / city.sources["section_demographics"].file,
        sections["section_code"],
        {"population": SECTION_POPULATION_INDICATOR, **SECTION_AGE_SHARE_INDICATORS},
        year=year,
    )
    shares = population[list(SECTION_AGE_SHARE_INDICATORS)].to_numpy() / 100
    if (shares < 0).any() or (shares.sum(axis=1) > 1).any():
        raise ValueError("Age shares of the neighbouring sections out of range")
    return gpd.GeoDataFrame(
        {
            "section_id": sections["section_code"],
            "municipality_name": sections["municipality_name"],
            "population": population["population"].astype(int).to_numpy(),
            "population_date": f"{year}-01-01",
            "share_under_18": shares[:, 0],
            "share_65_plus": shares[:, 1],
        },
        geometry=sections.geometry,
        crs=sections.crs,
    )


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


def _load_assigned_population(path: Path) -> pd.DataFrame:
    """Assigned population per centre, indexed by normalized centre name, with
    columns ASSIGNED_COLUMNS: the total (sum of the age bands) and the
    children, adults and older people of section 1.10."""
    bands = _read_observatory_counts(path, list(ASSIGNED_POPULATION_BANDS))
    incomplete = bands.index[bands.isna().any(axis=1)].tolist()
    if incomplete:
        raise ValueError(f"Centres without every assigned population band: {incomplete}")
    groups = bands.T.groupby(ASSIGNED_POPULATION_GROUPS).sum().T
    result = pd.DataFrame(
        {
            "assigned_population": bands.sum(axis=1),
            "assigned_children": groups["children"],
            "assigned_adults": groups["adults"],
            "assigned_older": groups["older"],
        }
    )
    result.index = result.index.map(_normalize_name)
    if result.index.duplicated().any():
        raise ValueError("Duplicated centre names in the Observatorio file")
    return result


def load_primary_care_activity(city: CityConfig, raw_dir: Path) -> pd.DataFrame:
    """Assigned population by age group and yearly visits of every primary
    care centre in the region with all of them (Observatorio de Resultados),
    to estimate the visit rate of each age group (section 1.10, D27).

    Columns: centre (Observatorio name), children, adults, older,
    paediatric_visits, family_visits.
    """
    path = raw_dir / city.sources["health_centre_assigned_population"].file
    counts = _read_observatory_counts(path, [*ASSIGNED_POPULATION_BANDS, *VISIT_INDICATORS])
    counts = counts.dropna()
    groups = counts[list(ASSIGNED_POPULATION_BANDS)].T.groupby(ASSIGNED_POPULATION_GROUPS).sum().T
    visits = counts[list(VISIT_INDICATORS)].rename(columns=VISIT_INDICATORS)
    return (
        pd.concat([groups[["children", "adults", "older"]], visits], axis=1)
        .rename_axis("centre")
        .reset_index()
    )


def _read_observatory_counts(path: Path, indicators: list[str]) -> pd.DataFrame:
    """Whole-number indicators of the Observatorio file, one row per centre and
    one column per indicator (NaN where a centre has no value)."""
    # Values are text: other indicators carry percentages ("77,23%"), so only
    # the requested rows are converted. Counts use "." as thousands separator.
    df = pd.read_csv(path, sep=";", encoding="cp1252", dtype=str)
    # The value column is named after the year ("Resultado 2025").
    value = next(c for c in df.columns if c.startswith("Resultado"))
    rows = df[
        (df["Apartado"] == ASSIGNED_POPULATION_SECTION)
        & df["Indicador"].isin(indicators)
        & df["Centro de Salud"].notna()
    ]
    rows = rows[rows[value].notna()]
    if not rows[value].str.fullmatch(r"\d{1,3}(\.\d{3})*").all():
        raise ValueError("Unexpected number format in the Observatorio counts")
    numbers = rows[value].str.replace(".", "", regex=False).astype(float)
    table = rows.assign(number=numbers).pivot_table(
        index="Centro de Salud", columns="Indicador", values="number", aggfunc="first"
    )
    return table.reindex(columns=indicators)


def _normalize_name(name: str) -> str:
    """Lower case, no accents, no "Centro de Salud"/"C.S." prefix, letters and digits only."""
    name = unicodedata.normalize("NFKD", name.lower()).encode("ascii", "ignore").decode()
    name = re.sub(r"^(c\.s\.|centro de salud)\s*", "", name)
    return re.sub(r"[^a-z0-9]", "", name)

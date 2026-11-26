"""Readers for INE (Instituto Nacional de Estadística) data that cover every
Spanish municipality, so any Spanish city adapter can reuse them. Quirks are
documented in docs/datos.md.
"""

import re
import zipfile
from collections.abc import Iterable, Mapping
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.geometry.base import BaseGeometry

# Atlas de Distribución de Renta de los Hogares (ADRH) tables by census section
# (one table per province and topic: "Indicadores de renta media y mediana",
# "Indicadores demográficos"…). All share the same long layout. Numbers use a
# dot as thousands separator and a comma as decimal separator (counts and
# euros are whole, percentages like "4,3" are not); "." or an empty cell
# means no data.
_ADRH_VALUE = re.compile(r"\d{1,3}(\.\d{3})*(,\d+)?")
_ADRH_MISSING = (".", "")
# Full INE census section code: province (2) + municipality (3) + district (2)
# + section (3), e.g. "2807901001".
SECTION_CODE = re.compile(r"\d{10}")


def read_section_atlas(
    path: Path,
    section_codes: Iterable[str],
    measures: Mapping[str, str],
    *,
    year: int | None = None,
) -> tuple[pd.DataFrame, int]:
    """Values per census section from an ADRH table.

    `section_codes` are full 10-digit INE codes; `measures` maps an output
    column name to the INE indicator name. Uses `year` if given, otherwise the
    latest year in which every given section has every measure. Returns (frame
    with `section_code` plus one float column per measure, in the order of
    `section_codes`; that year). Raises if the year does not cover all the
    sections.
    """
    sections = pd.Index(section_codes, dtype=str)
    if sections.duplicated().any() or not sections.str.fullmatch(SECTION_CODE.pattern).all():
        raise ValueError("Section codes must be unique 10-digit INE codes")

    df = pd.read_csv(path, sep=";", dtype=str, encoding="utf-8-sig", keep_default_na=False)
    df.columns = ["municipality", "district", "section", "indicator", "year", "value"]
    # Section labels look like "2807901001 Madrid sección 01001"; municipality
    # and district rows have no section label.
    code = df["section"].str.extract(r"^(\d{10})\b", expand=False)
    df = df[code.isin(sections) & df["indicator"].isin(measures.values())]
    df = df.assign(section_code=code)
    if df.empty:
        raise ValueError(f"None of the census sections is in {path.name}")

    present = ~df["value"].isin(_ADRH_MISSING)
    malformed = df.loc[present & ~df["value"].str.fullmatch(_ADRH_VALUE.pattern), "value"]
    if not malformed.empty:
        raise ValueError(f"Unexpected values in {path.name}: {malformed.unique()[:5].tolist()}")
    df = df[present].assign(
        value=lambda d: (
            d["value"]
            .str.replace(".", "", regex=False)
            .str.replace(",", ".", regex=False)
            .astype(float)
        )
    )

    table = df.pivot_table(
        index=["year", "section_code"], columns="indicator", values="value", aggfunc="first"
    )
    available = sorted(table.index.get_level_values("year").unique().astype(int), reverse=True)
    for candidate in [year] if year is not None else available:
        if candidate not in available:
            break
        values = table.loc[str(candidate)].reindex(index=sections, columns=list(measures.values()))
        if values.notna().all().all():
            values.columns = list(measures)
            return values.rename_axis("section_code").reset_index(), candidate
    which = f"Year {year}" if year is not None else "No year"
    raise ValueError(f"{which} of {path.name} covers every requested census section")


def read_census_sections(
    zip_path: Path, area: BaseGeometry, crs: str
) -> tuple[gpd.GeoDataFrame, int]:
    """INE census section boundaries (seccionado) that intersect the bounding
    box of `area`, given in `crs`.

    Returns (frame with `section_code` and `municipality_name`, geometry in
    `crs`; the year of the boundaries, from the file name
    "SECC_CE_<yyyymmdd>.shp").
    """
    target = zip_path.with_suffix("")
    if not target.exists():
        with zipfile.ZipFile(zip_path) as archive:
            archive.extractall(target)
    shp = next(target.rglob("SECC_*.shp"))
    match = re.search(r"_(\d{4})\d{4}$", shp.stem)
    if match is None:
        raise ValueError(f"Cannot read the year of the census sections from {shp.name}")
    box = gpd.GeoSeries([area], crs=crs)
    file_crs = gpd.read_file(shp, rows=1).crs
    bounds = tuple(box.to_crs(file_crs).total_bounds)
    sections = gpd.read_file(shp, bbox=bounds, encoding="utf-8").to_crs(crs)
    result = gpd.GeoDataFrame(
        {
            "section_code": sections["CUSEC"].astype(str),
            "municipality_name": sections["NMUN"].astype(str),
        },
        geometry=sections.geometry,
        crs=crs,
    )
    if not result["section_code"].str.fullmatch(SECTION_CODE.pattern).all():
        raise ValueError(f"Unexpected census section codes in {shp.name}")
    return result, int(match.group(1))

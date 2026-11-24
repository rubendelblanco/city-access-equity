"""Readers for INE (Instituto Nacional de Estadística) tables that cover every
Spanish municipality, so any Spanish city adapter can reuse them. Quirks are
documented in docs/datos.md.
"""

import re
from collections.abc import Iterable, Mapping
from pathlib import Path

import pandas as pd

# Atlas de Distribución de Renta de los Hogares (ADRH), "Indicadores de renta
# media y mediana" (one table per province). Values are whole euros written
# with a dot as thousands separator; "." or an empty cell means no data.
_ADRH_VALUE = re.compile(r"\d{1,3}(\.\d{3})*")
_ADRH_MISSING = (".", "")


def read_household_income_atlas(
    path: Path,
    municipality_code: str,
    section_codes: Iterable[str],
    measures: Mapping[str, str],
) -> tuple[pd.DataFrame, int]:
    """Income per census section from an ADRH "renta media y mediana" table.

    `section_codes` are the city's sections as district (2 digits) + section
    (3 digits), e.g. "01001"; `measures` maps an output column name to the INE
    indicator name. Uses the latest year in which every given section has every
    measure, and returns (frame with `section_code` plus one float column per
    measure, that year). Raises if no year covers all the sections.
    """
    sections = pd.Index(section_codes, dtype=str)
    if sections.duplicated().any() or not sections.str.fullmatch(r"\d{5}").all():
        raise ValueError("Section codes must be unique 5-digit district + section codes")

    df = pd.read_csv(path, sep=";", dtype=str, encoding="utf-8-sig", keep_default_na=False)
    df.columns = ["municipality", "district", "section", "indicator", "year", "value"]
    # Section labels look like "2807901001 Madrid sección 01001".
    code = df["section"].str.extract(r"^(\d{10})\b", expand=False)
    df = df[code.str[:5].eq(municipality_code) & df["indicator"].isin(measures.values())]
    df = df.assign(section_code=code.str[5:])
    if df.empty:
        raise ValueError(f"No census sections of municipality {municipality_code} in {path.name}")

    present = ~df["value"].isin(_ADRH_MISSING)
    malformed = df.loc[present & ~df["value"].str.fullmatch(_ADRH_VALUE.pattern), "value"]
    if not malformed.empty:
        raise ValueError(f"Unexpected income values: {malformed.unique()[:5].tolist()}")
    df = df[present].assign(
        value=lambda d: d["value"].str.replace(".", "", regex=False).astype(float)
    )

    table = df.pivot_table(
        index=["year", "section_code"], columns="indicator", values="value", aggfunc="first"
    )
    for year in sorted(table.index.get_level_values("year").unique(), reverse=True):
        values = table.loc[year].reindex(index=sections, columns=list(measures.values()))
        if values.notna().all().all():
            values.columns = list(measures)
            return values.rename_axis("section_code").reset_index(), int(year)
    raise ValueError("No year of the income atlas covers every census section of the city")

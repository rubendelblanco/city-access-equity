"""INE section atlas reader (docs/datos.md, "Renta por sección censal" and
"Población por sección censal del INE")."""

import pytest

from city_resources.sources.ine import read_section_atlas

MEASURES = {
    "median": "Mediana de la renta por unidad de consumo",
    "mean": "Renta neta media por persona",
}
HEADER = "﻿Municipios;Distritos;Secciones;Indicadores de renta media y mediana;Periodo;Total\n"


def _row(section: str, indicator: str, year: int, value: str) -> str:
    municipality = section[:5]
    return f"{municipality} City;{section[:7]} City distrito;{section} City sección;{indicator};{year};{value}\n"


def _write(tmp_path, rows: list[str]):
    path = tmp_path / "adrh.csv"
    path.write_text(HEADER + "".join(rows), encoding="utf-8")
    return path


def _full_year(year: int, sections: dict[str, tuple[str, str]]) -> list[str]:
    return [
        _row(code, MEASURES[key], year, value)
        for code, values in sections.items()
        for key, value in zip(("median", "mean"), values, strict=True)
    ]


def test_reads_latest_complete_year_and_thousands(tmp_path):
    rows = [
        # Municipality row and another municipality: ignored.
        "28079 City;;;Renta neta media por persona;2024;20.000\n",
        _row("2800601001", MEASURES["median"], 2024, "9.999"),
        *_full_year(2023, {"2807901001": ("31.850", "31.340"), "2807902005": ("12.100", "9.870")}),
        # 2024 is missing one section, so 2023 is used.
        *_full_year(2024, {"2807901001": ("32.000", "32.500")}),
        _row("2807902005", MEASURES["median"], 2024, "."),
        _row("2807902005", MEASURES["mean"], 2024, "10.000"),
        # A section missing as an empty cell in 2022: that year is not complete either.
        *_full_year(2022, {"2807901001": ("1.000", "1.000")}),
        _row("2807902005", MEASURES["median"], 2022, ""),
        _row("2807902005", MEASURES["mean"], 2022, "1.000"),
        # Old section that no longer exists: ignored.
        *_full_year(2023, {"2807901999": ("1.000", "1.000")}),
    ]
    income, year = read_section_atlas(
        _write(tmp_path, rows), ["2807902005", "2807901001"], MEASURES
    )
    assert year == 2023
    assert income["section_code"].tolist() == ["2807902005", "2807901001"]
    assert income["median"].tolist() == [12100.0, 31850.0]
    assert income["mean"].tolist() == [9870.0, 31340.0]


def test_raises_when_no_year_covers_every_section(tmp_path):
    rows = _full_year(2024, {"2807901001": ("1.000", "1.000")})
    with pytest.raises(ValueError, match="No year"):
        read_section_atlas(_write(tmp_path, rows), ["2807901001", "2807901002"], MEASURES)


def test_reads_decimal_commas(tmp_path):
    rows = _full_year(2024, {"2807901001": ("4,3", "1.234,5")})
    values, _ = read_section_atlas(_write(tmp_path, rows), ["2807901001"], MEASURES)
    assert values["median"].tolist() == [4.3]
    assert values["mean"].tolist() == [1234.5]


@pytest.mark.parametrize("value", ["31,5%", "1,234.5", "12.34"])
def test_rejects_unexpected_number_format(tmp_path, value):
    rows = _full_year(2024, {"2807901001": (value, "1.000")})
    with pytest.raises(ValueError, match="Unexpected values"):
        read_section_atlas(_write(tmp_path, rows), ["2807901001"], MEASURES)


def test_fixed_year_and_sections_of_several_municipalities(tmp_path):
    rows = [
        *_full_year(2024, {"2807901001": ("1.000", "2.000"), "2800601001": ("3.000", "4.000")}),
        *_full_year(2023, {"2807901001": ("5.000", "6.000"), "2800601001": ("7.000", "8.000")}),
    ]
    path = _write(tmp_path, rows)
    values, year = read_section_atlas(path, ["2800601001", "2807901001"], MEASURES, year=2023)
    assert year == 2023
    assert values["median"].tolist() == [7000.0, 5000.0]
    with pytest.raises(ValueError, match="Year 2022"):
        read_section_atlas(path, ["2807901001"], MEASURES, year=2022)


def test_rejects_short_section_codes(tmp_path):
    rows = _full_year(2024, {"2807901001": ("1.000", "1.000")})
    with pytest.raises(ValueError, match="10-digit"):
        read_section_atlas(_write(tmp_path, rows), ["01001"], MEASURES)

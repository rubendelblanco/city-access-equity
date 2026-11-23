import pytest

from city_resources.sources.madrid import parse_staffing_rows


def test_parse_staffing_rows_keeps_centres_and_fills_blanks() -> None:
    rows = [
        ["PERSONAL", None, "MÉDICO DE FAMILIA", "PEDIATRA", "ENFERMERO/A", "", "", "", ""],
        ["", "", "PP", "PP", "PP", "PP", "PP", "PP", "PP"],
        ["CENTRO", "C.S. ABRANTES", "17", "4", "9", "7", "10", "2", "1"],
        ["SUR", "C.S. PARLA ESTE", "5", "", "4", "1", "2", "", ""],
        ["NORTE", "C.S. NTRA. SRA. DE FÁTIMA", "12", "3", "8", "2", "6", "1", "1"],
    ]
    df = parse_staffing_rows(rows)
    assert list(df.index) == ["abrantes", "parlaeste", "ntrasradefatima"]
    assert df.loc["abrantes", "family_doctors"] == 17
    assert df.loc["parlaeste", "paediatricians"] == 0
    assert df.loc["parlaeste", "porters"] == 0


def test_parse_staffing_rows_rejects_unexpected_layout() -> None:
    with pytest.raises(ValueError):
        parse_staffing_rows([["CENTRO", "C.S. ABRANTES", "17", "4"]])

from city_resources.sources.madrid import read_health_zone_table


def test_health_zone_table_is_consistent() -> None:
    # Format checks live in the reader; here, the content of the Madrid table.
    table = read_health_zone_table()
    assert table["zone_code"].str.fullmatch(r"\d{3}").all()
    # One name per zone code.
    assert table.groupby("zone_code")["zone_name"].nunique().eq(1).all()
    # Every resolved link says how sure it is.
    resolved = table[table["evidence"] != "unresolved"]
    assert (resolved["confidence"] != "").all()
    # Every link comes from the municipal centre names.
    assert resolved["centre_name"].str.startswith("Centro de Salud ").all()

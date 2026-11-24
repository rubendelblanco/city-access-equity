from city_resources.sources.madrid import read_neighbour_centre_table


def test_neighbour_centre_table_is_consistent() -> None:
    # Format checks live in the reader; here, the content of the Madrid table.
    table = read_neighbour_centre_table()
    assert table["registry_id"].str.fullmatch(r"CS\d+").all()
    # The city's own centres come from the municipal file, never from this table.
    assert (table["municipality"] != "Madrid").all()
    named = table[table["evidence"] != "excluded"]
    assert named["staffing_name"].str.startswith("C.S. ").all()
    # Every exclusion says why.
    assert (table.loc[table["evidence"] == "excluded", "note"] != "").all()

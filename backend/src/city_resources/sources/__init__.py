"""Data source adapters: download each source for each city and normalize it
to a common format. Every source must be documented in docs/datos.md.

Common schema (all geometries in the city's metric CRS):

- zones (reporting units, e.g. neighbourhoods): zone_id, name, district_id,
  district_name, geometry (polygons)
- sections (demand units, e.g. census sections; each inside one zone):
  section_id, zone_id, population, population_date, geometry (polygons)
- facilities: facility_id, name, kind, capacity, geometry (points)
- section income (optional, `load_section_income`): section_id,
  income_median_equivalised (main measure), income_net_mean_per_person, plus
  the reference year
- section age (optional, `load_section_age`): section_id, age (single years,
  the last band open-ended), population
- neighbours for the edge effect (optional, both or neither; docs/metodologia.md
  section 1.9): `load_neighbour_centres(city, raw_dir, boundary, max_distance_m)`
  returns facilities outside the city within that straight-line distance of its
  boundary, with the facility columns; `load_neighbour_sections(...)` returns
  demand units outside the city that reach that distance: section_id,
  municipality_name, population, population_date, geometry

A city without finer demand units can return its zones as sections, with
section_id equal to zone_id.

Each city adapter is a module exposing `fetch`, `load_zones`, `load_sections`
and one `load_<resource>` function per resource type.
"""

from importlib import import_module
from types import ModuleType

from city_resources.cities import CityConfig


def get_adapter(city: CityConfig) -> ModuleType:
    return import_module(f"city_resources.sources.{city.adapter}")

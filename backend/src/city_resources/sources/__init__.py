"""Data source adapters: download each source for each city and normalize it
to a common format. Every source must be documented in docs/datos.md.

Common schema (all geometries in the city's metric CRS):

- zones: zone_id, name, district_id, district_name, population,
  population_date, geometry (polygons)
- facilities: facility_id, name, kind, capacity, geometry (points)

Each city adapter is a module exposing `fetch`, `load_zones` and one
`load_<resource>` function per resource type.
"""

from importlib import import_module
from types import ModuleType

from city_resources.cities import CityConfig


def get_adapter(city: CityConfig) -> ModuleType:
    return import_module(f"city_resources.sources.{city.adapter}")

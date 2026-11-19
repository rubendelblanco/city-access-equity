"""Per-city configuration. Nothing city-specific is hard-coded (D2)."""

import tomllib
from dataclasses import dataclass
from importlib import resources
from typing import Any


@dataclass(frozen=True)
class SourceConfig:
    url: str
    file: str


@dataclass(frozen=True)
class CityConfig:
    name: str
    slug: str
    adapter: str
    metric_crs: str
    spatial_unit: str
    sources: dict[str, SourceConfig]


def load_city(slug: str) -> CityConfig:
    """Load the configuration of a city from `cities/<slug>.toml`."""
    path = resources.files(__package__) / f"{slug}.toml"
    if not path.is_file():
        raise ValueError(f"Unknown city: {slug!r}")
    raw: dict[str, Any] = tomllib.loads(path.read_text(encoding="utf-8"))
    sources = {key: SourceConfig(**value) for key, value in raw.pop("sources", {}).items()}
    return CityConfig(**raw, sources=sources)

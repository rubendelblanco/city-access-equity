"""Filesystem locations for data. Override the root with CITY_RESOURCES_DATA_DIR."""

import os
from pathlib import Path

# backend/src/city_resources/paths.py -> repository root is three levels above `src`
REPO_ROOT = Path(__file__).resolve().parents[3]


def data_dir() -> Path:
    return Path(os.environ.get("CITY_RESOURCES_DATA_DIR", REPO_ROOT / "data"))


def raw_dir(city: str) -> Path:
    return data_dir() / "raw" / city


def processed_dir(city: str) -> Path:
    return data_dir() / "processed" / city


def web_data_dir(city: str) -> Path:
    """Static files served by the frontend (generated, not versioned)."""
    return REPO_ROOT / "frontend" / "public" / "data" / city

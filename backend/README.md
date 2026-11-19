# Backend

Pipeline de datos, modelos matemáticos y API (FastAPI). Gestionado con [uv](https://docs.astral.sh/uv/).

```powershell
uv sync                                                # instala dependencias
uv run python -m city_resources.pipeline madrid        # descarga datos y calcula (≈6 min la 1.ª vez)
uv run pytest                                          # tests
uv run uvicorn city_resources.api.main:app --reload   # API en http://127.0.0.1:8000/docs
```

## Paquetes

- `models/`: librería pura con los modelos (no depende del resto)
- `sources/`: adaptadores por ciudad y fuente
- `storage/`: GeoParquet y DuckDB
- `api/`: FastAPI
- `cities/`: configuración por ciudad

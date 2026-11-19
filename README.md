# tfg-recursos-ciudad

Análisis de la equidad espacial en el acceso a recursos públicos (centros de salud, juntas municipales, equipamientos…) por barrio. Ciudad inicial: Madrid.

TFG de Matemática Computacional. El planteamiento está en [docs/planteamiento.md](docs/planteamiento.md).

## Estructura

- [backend/](backend/): pipeline de datos, modelos matemáticos y API (Python, FastAPI)
- [frontend/](frontend/): aplicación web (Svelte, TypeScript, MapLibre)
- [docs/](docs/): planteamiento, metodología, fuentes de datos y decisiones
- `notebooks/`: exploración
- `data/`: datos descargados y procesados (no se versionan)

## Arrancar en desarrollo

```powershell
cd backend; uv sync; uv run uvicorn city_resources.api.main:app --reload
```

```powershell
cd frontend; npm install; npm run dev
```

Después, abre http://localhost:5173.

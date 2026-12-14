# city-access-equity

Proyecto personal: equidad espacial en el acceso a recursos públicos (centros de salud, juntas municipales, equipamientos…) por barrio. Ciudad inicial: Madrid.

**Contexto:** prototipo modular para comprobar si la idea funciona con datos reales ([D9](docs/decisiones.md#d9)). Prioriza lo que se pueda demostrar y deja las decisiones de método como provisionales, con sus alternativas. El repositorio es público ([D30](docs/decisiones.md#d30)).

## Reglas que siempre aplican

- La ciudad es un parámetro. Nada específico de Madrid va fijado en el código; va en la configuración de cada ciudad.
- Unidad espacial por defecto: barrio (o sección censal), nunca distrito. Ver [D1](docs/decisiones.md#d1).
- `data/raw/` y `data/processed/` no se versionan. Todo dato procesado tiene que poder regenerarse con un script.
- Cada implementación de un modelo tiene que corresponder exactamente a su formulación en `docs/metodologia.md`. Si hay que cambiar la fórmula, se cambia primero el documento.
- **Idioma ([D13](docs/decisiones.md#d13)), sin excepciones:**
  - **Todo lo relativo al desarrollo, SIEMPRE en inglés:** código, identificadores (variables, funciones, clases, módulos, paquetes, archivos de código), comentarios, docstrings, mensajes de log y error, tests, endpoints y campos de la API, claves de configuración, mensajes de commit y nombres de rama.
  - **En español:** la documentación (`docs/`, `CLAUDE.md`).
  - **En español e inglés:** los textos que ve el usuario en la interfaz ([D33](docs/decisiones.md#d33)). Viven en `frontend/src/i18n/` (y el recorrido guiado, en `frontend/src/stories/`); todo texto nuevo se añade en los dos idiomas.
  - **En inglés también:** el `README.md`, que es la presentación pública del repositorio ([D30](docs/decisiones.md#d30)).

## Dónde está cada cosa (léelo cuando la tarea lo requiera)

| Si vas a… | Lee antes |
|---|---|
| Entender el objetivo y el alcance del proyecto | `docs/planteamiento.md` |
| Descargar, limpiar o usar cualquier fuente de datos | `docs/datos.md` |
| Implementar o modificar un modelo (accesibilidad, desigualdad, optimización) | `docs/metodologia.md` |
| Proponer un cambio de enfoque, o saber por qué algo se hizo así | `docs/decisiones.md` |
| Repasar lo hecho o explicarlo | `docs/guia-estudio.md` |

## Mantener la documentación al día

- Fuente de datos nueva o problema encontrado en una existente → actualizar `docs/datos.md`.
- Decisión no trivial (de método, de datos o de alcance) → añadir una entrada en `docs/decisiones.md`, con su ancla.
- Al citar una decisión en cualquier documento, enlázala: `[D3](docs/decisiones.md#d3)`, nunca «D3» a secas.
- Pregunta abierta resuelta → moverla de «Preguntas abiertas» al apartado correspondiente y registrarla como decisión.

## Estructura y stack ([D10](docs/decisiones.md#d10)–[D12](docs/decisiones.md#d12))

- `backend/`: Python 3.13 con `uv`. Paquete `city_resources`:
  - `models/`: **librería pura**; no importa nada del resto del paquete
  - `sources/`: adaptadores por ciudad y fuente
  - `storage/`: GeoParquet + DuckDB
  - `api/`: FastAPI, solo para escenarios y optimización
  - `cities/`: un `.toml` por ciudad
- `frontend/`: Svelte 5 + TypeScript + Vite, MapLibre GL JS (imperativo, sin wrappers) y Observable Plot
- `notebooks/`: exploración
- `docs/`: documentación
- `data/`: `raw/` y `processed/<city>/`

## Comandos

- Pipeline: `uv run python -m city_resources.pipeline madrid` (desde `backend/`). Descarga los datos, calcula y deja GeoParquet en `data/processed/<city>/` y GeoJSON en `frontend/public/data/<city>/`. Usa caché; `--refresh` lo rehace todo. La primera vez tarda unos 20 minutos: la descarga de la red de OpenStreetMap (7 km alrededor del municipio), las distancias a los candidatos de la optimización y las heurísticas del objetivo de equidad. Las tres cosas quedan en caché.
- Backend: `uv run pytest`, `uv run ruff check`, `uv run uvicorn city_resources.api.main:app --reload` (desde `backend/`)
- Frontend: `npm run dev`, `npm run check`, `npm run build` (desde `frontend/`). En desarrollo, `/api` se redirige a `:8000`.
- Docker ([D31](docs/decisiones.md#d31)): `docker build -t city-access-equity .` (desde la raíz) empaqueta el mapa con los datos ya generados; `--build-arg DATA=pipeline` ejecuta antes el pipeline. `docker run --rm -p 8080:8080 city-access-equity`. La GitHub Action `docker.yml` publica la imagen en `ghcr.io/rubendelblanco/city-access-equity` con los datos de la release `data`. Para publicar datos nuevos, tras ejecutar el pipeline (desde la raíz): `tar -czf web-data-madrid.tar.gz -C frontend/public/data madrid`, `gh release upload data web-data-madrid.tar.gz --clobber`, `gh workflow run docker.yml` y `gh workflow run pages.yml`.
- Demo pública ([D32](docs/decisiones.md#d32)): https://rubendelblanco.github.io/city-access-equity/, desplegada por la GitHub Action `pages.yml` con los datos de la release `data`.

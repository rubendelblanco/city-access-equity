# tfg-recursos-ciudad

TFG de Matemática Computacional: equidad espacial en el acceso a recursos públicos (centros de salud, juntas municipales, equipamientos…) por barrio. Ciudad inicial: Madrid.

**Contexto:** todavía no hay tutor asignado (faltan unos curso y medio). El trabajo se adelanta como propuesta modular para presentarla al futuro tutor ([D9](docs/decisiones.md#d9)). Prioriza lo que se pueda demostrar y no des por cerrado un enfoque que el tutor podría cambiar.

## Reglas que siempre aplican

- La ciudad es un parámetro. Nada específico de Madrid va fijado en el código; va en la configuración de cada ciudad.
- Unidad espacial por defecto: barrio (o sección censal), nunca distrito. Ver [D1](docs/decisiones.md#d1).
- `data/raw/` y `data/processed/` no se versionan. Todo dato procesado tiene que poder regenerarse con un script.
- Cada implementación de un modelo tiene que corresponder exactamente a su formulación en `docs/metodologia.md`. Si hay que cambiar la fórmula, se cambia primero el documento.
- **Idioma ([D13](docs/decisiones.md#d13)), sin excepciones:**
  - **Todo lo relativo al desarrollo, SIEMPRE en inglés:** código, identificadores (variables, funciones, clases, módulos, paquetes, archivos de código), comentarios, docstrings, mensajes de log y error, tests, endpoints y campos de la API, claves de configuración, mensajes de commit y nombres de rama.
  - **En español:** la documentación (`docs/`, `README`, `CLAUDE.md`), la memoria del TFG y los textos que ve el usuario en la interfaz.

## Dónde está cada cosa (léelo cuando la tarea lo requiera)

| Si vas a… | Lee antes |
|---|---|
| Entender el objetivo y el alcance del TFG | `docs/planteamiento.md` |
| Descargar, limpiar o usar cualquier fuente de datos | `docs/datos.md` |
| Implementar o modificar un modelo (accesibilidad, desigualdad, optimización) | `docs/metodologia.md` |
| Proponer un cambio de enfoque, o saber por qué algo se hizo así | `docs/decisiones.md` |
| Repasar lo hecho o preparar su defensa | `docs/guia-estudio.md` |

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
- `docs/`: documentación y memoria
- `data/`: `raw/` y `processed/<city>/`

## Comandos

- Pipeline: `uv run python -m city_resources.pipeline madrid` (desde `backend/`). Descarga los datos, calcula y deja GeoParquet en `data/processed/<city>/` y GeoJSON en `frontend/public/data/<city>/`. Usa caché; `--refresh` lo rehace todo. La primera vez tarda unos 20 minutos: la descarga de la red de OpenStreetMap (7 km alrededor del municipio), las distancias a los candidatos de la optimización y las heurísticas del objetivo de equidad. Las tres cosas quedan en caché.
- Backend: `uv run pytest`, `uv run ruff check`, `uv run uvicorn city_resources.api.main:app --reload` (desde `backend/`)
- Frontend: `npm run dev`, `npm run check`, `npm run build` (desde `frontend/`). En desarrollo, `/api` se redirige a `:8000`.

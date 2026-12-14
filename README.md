# city-access-equity

[![CI](https://github.com/rubendelblanco/city-access-equity/actions/workflows/ci.yml/badge.svg)](https://github.com/rubendelblanco/city-access-equity/actions/workflows/ci.yml)
[![Docker image](https://github.com/rubendelblanco/city-access-equity/actions/workflows/docker.yml/badge.svg)](https://github.com/rubendelblanco/city-access-equity/pkgs/container/city-access-equity)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Who can walk to a public health centre in Madrid, is that access fairly shared, and where should new centres go?**

**[Open the interactive map →](https://rubendelblanco.github.io/city-access-equity/?lang=en)** (in English and Spanish)

This project measures spatial equity of access to public services at the level of the census section (about 1,400 residents each), using real open data and the street network. It started as a question: does an idea that sounds good on paper actually hold up with real data? This repository is the answer, an end-to-end prototype that downloads the data, runs the models, validates them against official figures and shows the results on an interactive map.

The first case is primary care in Madrid (129 health centres, 2,366 family doctors and paediatricians, 3.5 million residents in 2,462 census sections). The city and the resource are parameters, not hard-coded.

![Guided tour of the map: spatial clusters of poor access](docs/images/story.png)

## What it does

The work is split into three modelling blocks, each a pure, tested Python library, plus a map on top.

### 1. Measuring access

- **Walking distances on the street network** (OpenStreetMap, via OSMnx and a sparse Dijkstra), not straight lines. The real walk is a median 1.4 times the straight-line distance, and up to 2.3 times where motorways, railways or the river get in the way.
- **Floating catchment area models**: the classic **2SFCA** and the **3SFCA**, which splits each person among nearby centres so that nobody is counted several times. Gaussian distance decay, with a 1,500 m threshold justified against national, regional and municipal standards.
- **Validated against reality**: the demand each model assigns to a centre is compared with the official number of patients registered there (SERMAS). The 3SFCA raises the rank correlation from 0.03 to 0.58 and cuts the typical error from 61 % to 23 %.
- **Variants and robustness checks**: age-weighted demand (older residents use primary care more, with weights estimated from the health service's own activity data), the official catchment assignment, and an edge correction that adds 63 centres and 815 sections from 20 neighbouring municipalities.

![Access to family doctors by barrio, 3SFCA](docs/images/access.png)

### 2. Analysing inequality

- **Population-weighted Gini** and Lorenz curves, by census section and by barrio (the difference between the two is the modifiable areal unit problem, and it is reported, not hidden).
- **Spatial autocorrelation**: global Moran's I and local LISA clusters to locate pockets of poor access, validated against PySAL (`esda`).
- **Income and age**: a concentration index of access against household income, with **cluster bootstrap confidence intervals** (resampling whole barrios, B = 2,000) so that spatial dependence does not inflate significance.

![LISA clusters: where low access groups together](docs/images/lisa.png)

### 3. Optimising locations

If the city opened *k* new centres, where should they go? Three objectives, which answer different questions:

- **Maximal covering (MCLP)**: reach as many uncovered people as possible. Mixed integer programming (SciPy `milp`, HiGHS).
- **p-median**: minimise total walking distance. Mixed integer programming.
- **Equity**: minimise the Gini of 3SFCA access. The objective is neither linear nor submodular, so it is solved with heuristics (greedy, swap local search and simulated annealing) on a sparse reformulation that evaluates a candidate in about 0.3 ms. Three independent methods agree up to five centres and differ by less than 0.4 % beyond that.

![Five new centres chosen to equalise access](docs/images/new-centres.png)

## Key findings (Madrid, health centres)

- **Doctors are fairly shared per patient; centres are not where people are.** Within the official catchments the Gini is 0.11; potential walking access (3SFCA) gives 0.28. The inequality is geographic, not organisational.
- **About 264,000 people (7.5 %) have no health centre within 1,500 m.** The largest pockets are new developments on the edge of the city (Ensanche de Vallecas, Valdebebas, El Cañaveral…).
- **Lower-income areas are slightly better served, not worse**: the concentration index is −0.044 (95 % CI −0.071 to −0.019). Small next to the overall Gini.
- **Equity and coverage pull in different directions.** With ten new centres, the equity objective brings the Gini down to 0.242 (MCLP: 0.260) but leaves 47,000 more people without a centre nearby. Choosing between them is a political decision, and the tool makes the trade-off visible.

Every number, assumption and open question is documented, with its justification and alternatives (see [Documentation](#documentation)).

## Tech stack

| Layer | Tools |
|---|---|
| Data pipeline and models | Python 3.13, uv, NumPy, SciPy (sparse matrices, `milp`/HiGHS), GeoPandas, OSMnx, NetworkX, pytest, ruff |
| Storage | GeoParquet, DuckDB |
| API | FastAPI (scenarios and on-demand optimisation) |
| Front end | Svelte 5, TypeScript, Vite, MapLibre GL JS, Observable Plot |
| Deployment | Docker (multi-stage build), nginx, GitHub Actions, GitHub Container Registry |

The models package (`backend/src/city_resources/models/`) imports nothing from the rest of the code base: it takes matrices and returns results, so it can be tested on hand-worked examples and reused for another city or resource.

## Running it

Requirements: [uv](https://docs.astral.sh/uv/) and Node.js.

```bash
# 1. Download the data and compute everything (about 20 minutes the first time, cached afterwards)
cd backend
uv sync
uv run python -m city_resources.pipeline madrid

# 2. API (scenarios and optimisation)
uv run uvicorn city_resources.api.main:app --reload

# 3. Front end, in another terminal (http://localhost:5173)
cd frontend
npm install
npm run dev
```

Tests and checks: `uv run pytest` and `uv run ruff check` in `backend/`, `npm run check` in `frontend/`.

## Try it with Docker

The quickest way to see the map, with nothing to clone or build:

```bash
docker run --rm -p 8080:8080 ghcr.io/rubendelblanco/city-access-equity
```

Then open http://localhost:8080. The same site is also published on [GitHub Pages](https://rubendelblanco.github.io/city-access-equity/) by [another workflow](.github/workflows/pages.yml). The image is built by [GitHub Actions](.github/workflows/docker.yml), smoke tested and published to the GitHub Container Registry, tagged `latest` and with the short commit SHA. Its data comes from the pipeline's output attached to the [`data` release](https://github.com/rubendelblanco/city-access-equity/releases/tag/data), because one of the sources rejects automated downloads from cloud servers such as GitHub's runners.

The map is a static site, so the image is just nginx serving the built front end and the data (about 100 MB). It listens on `$PORT` (default 8080), so it runs as is on Cloud Run, Fly.io, Render or any container host, and `/healthz` answers `ok` for health checks.

To build it yourself:

```bash
# With the data the pipeline has already generated in frontend/public/data/
docker build -t city-access-equity .

# From scratch, letting Docker run the pipeline (about 15 minutes, downloads ~1 GB of open data)
docker build -t city-access-equity --build-arg DATA=pipeline .
```

## Project structure

```
backend/
  src/city_resources/
    models/     pure library: accessibility, inequality, optimisation, demand
    sources/    adapters per city and data source
    storage/    GeoParquet + DuckDB
    api/        FastAPI
    cities/     one .toml per city (all city-specific settings live here)
    pipeline.py end-to-end pipeline
  tests/
frontend/       Svelte app with the map and the guided tour
deploy/         nginx configuration for the Docker image
docs/           methodology, data sources, decisions (in Spanish)
notebooks/      exploration
data/           raw and processed data (not versioned, regenerated by the pipeline)
```

## Documentation

The detailed documentation is in Spanish:

- [docs/planteamiento.md](docs/planteamiento.md): goals and scope.
- [docs/metodologia.md](docs/metodologia.md): the mathematical formulation of every model, the findings and the open questions. The code follows it exactly.
- [docs/datos.md](docs/datos.md): every data source, how it is processed and the problems found in it.
- [docs/decisiones.md](docs/decisiones.md): a log of the method, data and scope decisions, each with its reasons and alternatives.
- [docs/guia-estudio.md](docs/guia-estudio.md): a guided summary of the whole project with frequently asked questions.

## Data sources

All data is open and is downloaded by the pipeline; none is stored in this repository.

- **Street network**: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, ODbL.
- **Census sections and population by age**: Instituto Nacional de Estadística (INE) and Ayuntamiento de Madrid (Padrón municipal).
- **Household income**: INE, Atlas de Distribución de Renta de los Hogares.
- **Barrio boundaries**: Ayuntamiento de Madrid, open data portal.
- **Health centres, staffing, registered population and activity**: Comunidad de Madrid (SERMAS, Observatorio de Resultados) open data.
- **Base map**: OpenFreeMap, © OpenMapTiles.

## Status

A working prototype for one city and one resource. Next steps: other municipal facilities, a second city to prove the design is truly generic, and public transport travel times.

## License

The code is released under the [MIT License](LICENSE). The data keeps the licence of each source listed above.

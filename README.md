# Coffee and cocoa yields in Colombia

[![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)](https://www.python.org)
[![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)](https://pandas.pydata.org)
[![NumPy](https://img.shields.io/badge/NumPy-013243?logo=numpy&logoColor=white)](https://numpy.org)
[![SciPy](https://img.shields.io/badge/SciPy-0C55A5?logo=scipy&logoColor=white)](https://scipy.org)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-B34700?logo=scikitlearn&logoColor=white)](https://scikit-learn.org)
[![LightGBM](https://img.shields.io/badge/LightGBM-2E7D32)](https://lightgbm.readthedocs.io)
[![statsmodels](https://img.shields.io/badge/statsmodels-3F51B5)](https://www.statsmodels.org)

[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org)
[![Alembic](https://img.shields.io/badge/Alembic-5D4037)](https://alembic.sqlalchemy.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-00796B?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?logo=javascript&logoColor=black)](https://developer.mozilla.org/docs/Web/JavaScript)
[![HTML5](https://img.shields.io/badge/HTML5-C7401B?logo=html5&logoColor=white)](https://developer.mozilla.org/docs/Web/HTML)
[![CSS](https://img.shields.io/badge/CSS-663399?logo=css&logoColor=white)](https://developer.mozilla.org/docs/Web/CSS)
[![nginx](https://img.shields.io/badge/nginx-00752F?logo=nginx&logoColor=white)](https://nginx.org)

[![Docker](https://img.shields.io/badge/Docker-1D63ED?logo=docker&logoColor=white)](https://www.docker.com)
[![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-1F6FEB?logo=githubactions&logoColor=white)](https://github.com/features/actions)
[![Railway](https://img.shields.io/badge/Railway-0B0D0E?logo=railway&logoColor=white)](https://railway.com)
[![pytest](https://img.shields.io/badge/pytest-0A6EAA?logo=pytest&logoColor=white)](https://pytest.org)
[![Ruff](https://img.shields.io/badge/Ruff-30173D?logo=ruff&logoColor=white)](https://docs.astral.sh/ruff)
[![ESLint](https://img.shields.io/badge/ESLint-4B32C3?logo=eslint&logoColor=white)](https://eslint.org)

**Website:** <https://colombia-crops.up.railway.app/>

Reproducible project that studies the municipal yield of coffee and cocoa with
open data: how much climate adds, which other data help, whether location helps
to choose where to sow, and between which limits the next years may fall. The
answers are in [RESULTS.md](docs/RESULTS.md); the whole process, from the
sources to the tests, in [RESEARCH.md](docs/RESEARCH.md), also
[in Spanish](docs/RESEARCH.es.md), and the choices made, in
[DECISIONS.md](docs/DECISIONS.md).

## Usage

Only Docker is needed. Start everything (downloads, analysis and app):

```sh
docker compose up --build
```

| Part | Address | To change the port |
|---|---|---|
| Page | http://localhost:8080 | `APP_PORT` |
| API and its documentation | http://localhost:8000/docs | `BACKEND_PORT` |
| Database, with Adminer | http://localhost:8081 | `ADMINER_PORT` |

They are only open on this computer. In Adminer, choose the system `PostgreSQL`,
the server `postgres`, the user `yields`, the password `local` and the database
`yields`.

Open only the app, with data that are already generated:

```sh
docker compose up -d --build --no-deps postgres adminer backend frontend
```

Stop:

```sh
docker compose down
```

The `migrations` service creates or updates the tables of Postgres first. Data
flow: `data` (pipeline) → Postgres → `backend` (FastAPI) → `frontend`. The
first run downloads about 2 GB. Later runs only repeat the stages whose code,
libraries or data changed. To repeat the whole analysis without downloading
again, and train every model, set `FORCE=1`:

```powershell
$env:FORCE=1; docker compose up --build; Remove-Item Env:FORCE
```

## Monthly update

```powershell
$env:REFRESH=1; docker compose up --build; Remove-Item Env:REFRESH
```

`up` stops the app until the analysis ends. If it is already open and should
stay available, use `docker compose run --rm --build data` instead of `docker
compose up --build`: the backend loads the new data on its own.

With `REFRESH=1` the pipeline does the following, without code changes:

1. Requests again the sources that publish new versions: yields (EVA), Coffee
   Federation, ONI, prices, credit, soils, suitability, harvest calendar and
   municipalities. When one fails or arrives truncated, the previous copy is
   kept and the report says so.
2. Takes as final year the last one that the EVA have complete. A new year
   triggers the download of its climate and is added to the tests.
3. If any data changed, repeats the cleaning and the audit, trains again the
   models whose data are different and rebuilds the tables. If nothing changed,
   skips the analysis and only updates the dates.
4. Loads the processed data into Postgres and rewrites `docs/RESULTS.md` and
   `docs/RESEARCH.md`, this one also in Spanish. The text of the research is in
   `research.md` and `research.es.md`, in
   `data/src/services/publishing/report`.

The EVA are published once a year, so in most months only the national data
change and the results are equal or very similar. The seed and the
hyperparameters are fixed in the code. There are no stored models or manual
steps. The predictions of the slow models are kept in
`data/storage/interim/predictions` and used again only when nothing that decides
them has changed. That folder can be deleted at any time.

## Structure

| Folder | Role |
|---|---|
| `data/` | Pipeline: downloads, cleaning, models, result tables, report and load into Postgres |
| `database/` | Migrations (Alembic) that define the tables of Postgres |
| `backend/` | API (FastAPI) that reads Postgres and assesses a site |
| `frontend/` | Static site (HTML, CSS and JavaScript, no build step), served by nginx |
| `docs/` | Results, research and decisions, and the delivered tables in `docs/results/` |
| `scripts/` | Checks of style, types, language, results and whole app, and the load of production |
| `.github/` | Continuous integration and deployment |
| `.claude/` | Skills that help Claude Code to contribute |

The first four folders have their own `Dockerfile` and `tests/`, and
`docker-compose.yml` joins them. In `data/` and `backend/`, `src/` is split by
responsibility:

| Layer | `data/src` | `backend/src` |
|---|---|---|
| `config` | Paths and constants | Environment settings |
| `io` | Dataclasses (`schemas`), `readers` and `writers` | Dataclasses and Postgres reader |
| `clients` | HTTP client, downloader, one class per source and Postgres | |
| `transforms` | Business logic without input or output: `eva`, `climate`, `features`, `location` | Distances, zones and warming |
| `modeling` | `models` with a common interface, and `evaluation` | |
| `services` | Ingestion, preparation, `experiments`, `publishing` and `pipeline` | Dataset store, site validation and assessment |
| `api` | | HTTP routes |

`frontend/src` has `clients` (backend), `components` (views, charts and map),
`services` (logic without DOM), `i18n` (every text of the page,
in Spanish and English), `styles` and `fonts` (Bricolage Grotesque and Figtree,
served by the page itself, with their licenses). The page starts in Spanish; add
`?lang=en` to the address to share it in English.

To add a source, write a class with `tasks()` and list it in
`clients/sources/catalog.py`. To add a model, implement `fit` and `predict`. To
add an experiment, implement `run` and list it in `EXPERIMENTS`
(`services/pipeline/pipeline.py`).

## Contributing

[CLAUDE.md](CLAUDE.md) has the rules of the code and the steps of the usual
changes. They are useful for people too. One command checks the language, the
style, the types and the tests of the whole repository:

```sh
docker compose run --rm checks
```

To fix the format automatically before checking:

```sh
docker compose run --rm checks fix
```

It ends with a notice when the code changed under a section of the research
article. The `update-article` skill has the steps to review it, and this command
records that it was reviewed:

```sh
docker compose run --rm --entrypoint python checks scripts/check_article.py accept
```

To see whether a change altered the delivered tables, compared with the last
commit:

```sh
docker compose run --rm --entrypoint python checks scripts/compare_results.py
```

The tests that need the database are skipped there. They run with:

```sh
docker compose run --rm data pytest -q tests
```

```sh
docker compose run --rm migrations pytest -q tests
```

```sh
docker compose run --rm --no-deps backend pytest -q tests
```

This one builds every image and runs those tests and the whole app with a
temporary database and invented data. It needs Bash and does not touch your
data:

```sh
bash scripts/test_app.sh
```

GitHub Actions runs `checks` and `test_app.sh` on every pull request and every
merge to `main`.

The pipeline writes its progress to `data/logs/pipeline.log`.

## Deployment

There is one environment, production, on Railway. Merging to `main` deploys
nothing. A tag of a commit of `main` does:

```sh
git tag v1.0.0
git push origin v1.0.0
```

The workflow repeats the checks and then, only for the folders that changed
since the last deployed release, applies the migrations, deploys `backend` and
deploys `frontend`, in that order. The first failure stops the rest. The release
is deployed again with "Re-run failed jobs".

### Published images

After the deployment, the same workflow publishes the images of the release in
GitHub Container Registry, all three even when only one changed. Their tag is
the one of the release:

| Image | Folder |
|---|---|
| `ghcr.io/dilson1502/groot/migrations` | `database/` |
| `ghcr.io/dilson1502/groot/backend` | `backend/` |
| `ghcr.io/dilson1502/groot/frontend` | `frontend/` |

```sh
docker pull ghcr.io/dilson1502/groot/backend:<tag>
```

They have the code, not the data, which the pipeline loads into Postgres.
Railway does not use them: it builds its own from the same commit.

### Setup, only once

1. In Railway, create a project with a Postgres database (version 17 or later)
   and two empty services, `backend` and `frontend`. Do not connect them to
   GitHub, or they would deploy on every merge.
2. In the settings of the database, enable the public access, which the
   migrations and the data load need.
3. Set the variables and the healthcheck of each service:

   | Service | Variables | Healthcheck path |
   |---|---|---|
   | `backend` | `PORT=8000`, `DATABASE_URL=${{Postgres.DATABASE_URL}}` | `/api/v1/health` |
   | `frontend` | `PORT=80`, `BACKEND_URL=http://backend.railway.internal:8000` | `/` |

   Generate a public domain only for `frontend`.
   If the backend service has another name, `BACKEND_URL` uses the private
   domain that its Networking settings show.
4. In GitHub, create the environment `prod` (Settings > Environments) with:

   | Kind | Name | Value |
   |---|---|---|
   | Secret | `RAILWAY_API_TOKEN` | Token of the Railway workspace, from the account settings |
   | Secret | `DATABASE_URL` | `DATABASE_PUBLIC_URL` of the database |
   | Variable | `RAILWAY_PROJECT_ID` | ID of the project, which its address in Railway shows |
   | Variable | `RAILWAY_BACKEND_SERVICE` | Name of the backend service, such as `backend` |
   | Variable | `RAILWAY_FRONTEND_SERVICE` | Name of the page service, such as `frontend` |

5. Push the first tag. It creates the tables and stops, because there are no
   data yet. Load them as explained below and choose "Re-run failed jobs".

### Production data

The pipeline runs on a computer, not on Railway. After a run, copy its data to
production. The command asks for the `DATABASE_PUBLIC_URL` of the database:

```sh
docker compose run --rm production-load
```

It replaces every row in one transaction, so a failure keeps the previous data,
and it refuses to run when the tables of both databases have different versions.
The backend loads the new data on its own.

## Database

The tables are defined by the migrations in `database/migrations/versions`.
`docker compose up` applies the pending ones before the pipeline. To apply them
without anything else:

```sh
docker compose run --rm --build migrations
```

To write a new one, create its file and fill in `upgrade` and `downgrade`:

```sh
docker compose run --rm migrations alembic revision --rev-id 0002 -m "add a column"
```

To query the tables:

```sh
docker compose exec postgres psql -U yields -c "SELECT * FROM serving.crop_validation"
```

The data stay in the `postgres-data` volume, and `docker compose down` keeps it.
If the volume is deleted (`docker compose down -v`), the next `docker compose
up` loads it again without repeating the analysis.

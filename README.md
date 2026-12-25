# Coffee and cocoa yields in Colombia

Reproducible project that studies the municipal yield of coffee and cocoa with
open data: how much climate adds, which other data help, and whether location
helps to choose where to sow. The answers are in [RESULTS.md](RESULTS.md) and
the choices made, in [DECISIONS.md](DECISIONS.md).

## Usage

Only Docker is needed. Start everything (downloads, analysis and app at
http://localhost:8080):

```sh
docker compose up --build
```

Open only the app, with data that are already generated:

```sh
docker compose up -d --build --no-deps postgres backend frontend
```

Stop:

```sh
docker compose down
```

The `migrations` service creates or updates the tables of Postgres first. Data
flow: `data` (pipeline) → Postgres → `backend` (FastAPI) → `frontend`. The
first run downloads about 2 GB. Later runs skip the finished stages. To repeat
the whole analysis without downloading again, set `FORCE=1`:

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
   Federation, ONI, prices, credit, coca, soils, suitability, harvest calendar
   and municipalities. When one fails or arrives truncated, the previous copy is
   kept and the report says so.
2. Takes as final year the last one that the EVA have complete. A new year
   triggers the download of its climate and is added to the tests.
3. If any data changed, repeats the cleaning and the audit, trains the models
   again and rebuilds the tables. If nothing changed, skips the analysis and
   only updates the dates.
4. Loads the processed data into Postgres and rewrites `RESULTS.md`.

The EVA are published once a year, so in most months only the national data
change and the results are equal or very similar. Models are trained on every
run, with the seed and hyperparameters fixed in the code. There are no stored
models or manual steps.

## Structure

| Folder | Role |
|---|---|
| `data/` | Pipeline: downloads, cleaning, models, result tables, report and load into Postgres |
| `database/` | Migrations (Alembic) that define the tables of Postgres |
| `backend/` | API (FastAPI) that reads Postgres and assesses a site |
| `frontend/` | Static site (HTML, CSS and JavaScript, no build step), served by nginx |
| `results/` | Delivered tables, CSV and Parquet |
| `tools/` | Checks of style, types, language and results |
| `.claude/` | Skills and agents that help Claude Code to contribute |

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
in Spanish and English) and `styles`. The page starts in Spanish; add `?lang=en`
to the address to share it in English.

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

To see whether a change altered the delivered tables, compared with the last
commit:

```sh
docker compose run --rm --entrypoint python checks tools/compare_results.py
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

The pipeline writes its progress to `data/logs/pipeline.log`.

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

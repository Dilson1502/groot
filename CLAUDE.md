# Coffee and cocoa yields in Colombia

Pipeline, API and page about municipal coffee and cocoa yields. Read
[README.md](README.md) for the usage and the structure, and
[DECISIONS.md](docs/DECISIONS.md) before changing a method, a rule or a limit.

## Data flow

`data` (downloads → cleaning → models → `docs/results/`, `docs/RESULTS.md` and
`docs/RESEARCH.md`, also in Spanish) → Postgres → `backend` (FastAPI) → `frontend` (static page).
`database` has the migrations that define the tables. The four parts share no
files: only the database schema and the API.

## Commands

Everything runs in Docker. Nothing needs to be installed.

| Goal | Command |
|---|---|
| Check everything before a commit | `docker compose run --rm checks` |
| Fix the format, then check | `docker compose run --rm checks fix` |
| Test the images and the whole app | `bash scripts/test_app.sh` |
| Copy the local data to production | `docker compose run --rm production-load` |
| Start everything | `docker compose up --build` |
| Run only the pipeline | `docker compose run --rm --build data` |
| Apply the pending migrations | `docker compose run --rm --build migrations` |
| Restart the app after a change | `docker compose up -d --build --no-deps backend frontend` |
| Compare the tables with the last commit | `docker compose run --rm --entrypoint python checks scripts/compare_results.py` |

Each stage is repeated only when something that it uses changes: its code with
everything it imports, the libraries, its data or its outputs. Comments,
docstrings and format do not count. The slow models are not trained again when
their code and their data are the same. From scratch it takes about 22
minutes, so run it in the background and read `data/logs/pipeline.log`.

## Rules

1. **Everything is in English:** code, comments, documents, file names, columns,
   values and report. Spanish is only allowed for the names that the sources
   use, in `data/src/clients/sources` and `data/src/io/readers`, and for the
   Spanish texts of the page and of the research article. The page is in both
   languages: every text goes in `es.js` and in `en.js`, in
   `frontend/src/i18n`. So is the article: `docs/RESEARCH.es.md` comes from
   `research.es.md` and `spanish.py`, in
   `data/src/services/publishing/report`.
2. **Google style guides**, 80 columns. The tools decide the format; do not
   disable a rule to pass a check.
3. **Every function has types and documentation**, private ones too.
   - Python: annotations on every argument and return; docstring with `Args:`,
     `Returns:` or `Yields:`, and `Raises:`. Dataclasses list `Attributes:`.
   - JavaScript: JSDoc with a description, `@param {type}` and
     `@return {type}`. Shared types are in `frontend/src/types.js`.
   - Shell: header comment with globals, arguments, outputs and return value.
   - Tests have types, and names that say what they check. Only their fixtures
     and helpers need docstrings.
   - Every docstring, JSDoc text, comment and function name starts with a verb in
     the imperative: "Return the mean", never "Returns the mean" or "The mean".
     Functions that answer yes or no start with `is`, `has` or `can`. Exempt:
     fixtures, properties and the methods with texts in `frontend/src/i18n`,
     which are named after their value. `scripts/check_wording.py` lists the
     accepted verbs: add the one that is missing.
   - No magic values: a number or a text with a meaning is a constant with a
     name and, if it is a choice, a comment with the reason. Plain 0, 1 and 2
     are fine, and so are the examples of the tests.
4. **Import modules, not names** (`from src.config import settings`), one per
   line. Exceptions: `typing` and `collections.abc`.
5. **Each layer has one job.** Dependencies only go down this list:
   `services` → `modeling`, `clients` → `transforms` → `io` → `config`.
   - `io`: dataclasses (`schemas`), `readers` and `writers`.
   - `clients`: external services. `clients/sources` may use `io/readers`.
   - `transforms`: business logic, without input or output.
   - `modeling`: models and their evaluation.
   - `services`: use cases. `api` (backend) only translates HTTP.
6. **Depend on interfaces.** Sources, models, schemes, experiments and outputs
   follow a `Protocol`. Extend by adding a class, not a condition.
7. **Only migrations change the tables.** Never edit a migration that is already
   in `main`: add another one, with its `downgrade`.
8. **No figure is written by hand.** The report and the page only show values
   that come from the tables or the API.
9. **Results are honest.** A contribution counts only when its interval does not
   include zero. Null results are valid. Do not tune a model, a threshold or a
   rule after seeing test results; if it is unavoidable, say so in
   `docs/DECISIONS.md`.
10. **Reproducible.** Fixed seeds, pinned versions, no notebooks, no manual steps
    and no stored models. A new month or year must not need code changes.
11. **The page** has no framework, no build step and no external requests. It
    works at 390 px, in light and dark mode and with the keyboard, and it never
    gives investment advice.
12. **Privacy.** Coordinates may point to someone's land: they are never
    logged or sent in an address, only in the body of a request.

## Usual changes

Each one has a skill in `.claude/skills` with the steps:

- `check`: verify a change before a commit.
- `add-data-source`: add an external dataset, from the download to the models.
- `add-experiment`: add a model, a comparison or a result table.
- `change-served-data`: take a new value from the pipeline to the page.
- `update-article`: bring the research article up to date, in both languages.
  The checks list the sections whose code changed.
- `monthly-update`: refresh the data and review what changed.

Two agents in `.claude/agents` review without editing: `style-reviewer` (rules
of this file that no tool can check) and `results-auditor` (whether the tables,
the report and the page support what they say).

## Git

Small commits with an imperative subject in English. Commit `docs/results/`,
`docs/RESULTS.md`, `docs/RESEARCH.md` and `docs/RESEARCH.es.md` together with
the change that altered them. Never push or publish unless asked.
A tag `v*` deploys to production: never create one unless asked.

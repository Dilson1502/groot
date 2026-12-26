---
name: check
description: Verify a change in this repository before a commit. Use after editing any code, document, configuration or result, and whenever asked to lint, type-check, format or test.
---

# Verify a change

1. Fix the format and run every check. It takes less than a minute:

   ```sh
   docker compose run --rm checks fix
   ```

   After changing a `requirements.txt` or `frontend/package.json`, build the
   image first with `docker compose build checks`.

2. Fix what fails in the code. Do not add `noqa`, `type: ignore` or
   `eslint-disable` unless the tool is wrong; in that case, add a comment that
   says why.

3. If code under `data/src` changed, run the pipeline in the background and
   compare the tables with the last commit:

   ```sh
   docker compose run --rm --build data
   docker compose run --rm --entrypoint python checks scripts/compare_results.py
   ```

   A refactor must leave every table equal. If a change of method altered them,
   say which figures and conclusions changed.

4. If the migrations, the backend or the pipeline changed, run the tests that need
   the database:

   ```sh
   docker compose run --rm data pytest -q tests
   docker compose run --rm --build migrations pytest -q tests
   docker compose run --rm --no-deps --build backend pytest -q tests
   ```

5. If the page changed, rebuild it with
   `docker compose up -d --build --no-deps backend frontend`, open
   http://localhost:8080 and check that the browser console has no errors:
   - coffee at `1.85, -76.05`: zone, tables and charts, and the forecast with
     its limits after the history, one row per year with its reliability;
   - coffee at `-1.5, -71.5`: too far to classify;
   - `-76.05, 1.85`: the message suggests the right order;
   - cocoa at any site: the reason why there is no class;
   - five sites in the comparison: the chart overlaps the first four, each with
     its color, and the fifth explains the limit;
   - the other language, with a result on screen: nothing stays untranslated;
   - 390 px wide, without horizontal scrolling, and in dark mode.

6. Report what was run and its result. Name anything that was not checked.

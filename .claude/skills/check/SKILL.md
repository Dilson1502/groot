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
   - coffee in Pitalito, by typing its name and through its department: level,
     forecast with its limits and reliability for each year, chart, and the
     details that each figure opens;
   - the plot of Pitalito, from the line under its name: at `2.2, -75.65` the
     page asks whether to change to Garzón, and staying keeps the history of
     Pitalito; at `-1.5, -71.5` there is no level, because it is too far;
     `-76.05, 1.85` suggests the right order;
   - cocoa in any municipality: the reason why there is no level;
   - four municipalities in the comparison of coffee: the chart overlaps them,
     each with its color and shape, and there is no room for another; the
     comparison of cocoa has its own list;
   - the other language, with a result on screen: nothing stays untranslated;
   - 390 px wide, without horizontal scrolling, and in dark mode.

6. Report what was run and its result. Name anything that was not checked.

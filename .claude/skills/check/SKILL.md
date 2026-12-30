---
name: check
description: Verify a change in this repository before a commit, with the tools and by reading it against the rules that no tool can check. Use after editing any code, document, configuration or result, and whenever asked to lint, type-check, format, test or review a change.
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
   say which figures and conclusions changed, and follow the `audit-results`
   skill.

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
   - the calculator, from the button under the forecast: with 30,000,000 pesos of
     expenses and a price of 17,200,000 per ton, a hectare in Pitalito shows a
     gain, and a loss when the harvest is low; changing to kilos keeps the
     result; cocoa has its own figures;
   - four municipalities in the comparison of coffee: the chart overlaps them,
     each with its color and shape, and there is no room for another; the
     comparison of cocoa has its own list;
   - the other language, with a result on screen: nothing stays untranslated;
   - 390 px wide, without horizontal scrolling, and in dark mode.

6. Read the whole change with `git diff HEAD`, and the files around it, against
   the rules of `CLAUDE.md`. Look for what the tools cannot see:
   - **Layers.** Logic in `api`, `io` or `clients` that belongs in `transforms`
     or `services`; input or output inside `transforms`; imports that go up.
   - **Responsibility.** Functions or classes that do two things, conditions on
     a type where a new class fits, dependencies on a concrete class where there
     is a `Protocol`.
   - **Documentation.** Docstrings that repeat the name, are out of date or omit
     units, missing values or errors. Comments that say what instead of why. A
     verb that is there only to pass `scripts/check_wording.py`.
   - **Names.** Unclear or inconsistent between the pipeline, the database, the
     API and the page; units that are missing.
   - **Duplication** of something that already exists in the repository.
   - **Constants** without an explanation, magic values that the linters miss,
     such as factors in a formula, and paths outside `settings.py`.
   - **Tests** that would pass if the code were wrong.
   - **Documents** that the change leaves out of date: `README.md`,
     `docs/DECISIONS.md`, `CLAUDE.md` and the skills.

   Fix what breaks a rule, and repeat the steps that the fix affects. If the
   request was only to review, do not edit: report each finding with its file
   and line, the rule and a concrete fix, the most important first. Leave out
   preferences that the rules do not cover.

7. Report what was run and its result. Name anything that was not checked.

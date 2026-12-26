<!--
Write everything in English. The title is a short imperative subject, such as
"Add the soil source". Keep one goal per pull request, in small commits.
Delete the sections marked "only if" that do not apply.
The rules are explained in CLAUDE.md, and past choices in docs/DECISIONS.md.
-->

## What changes and why

<!-- The problem, the solution and anything the reviewer should look at. -->

## How it was checked

<!-- The commands you ran and their results. Name what you did not check. -->

## Every pull request

- [ ] `docker compose run --rm checks` ends with "Everything is right".
- [ ] No check was disabled, or a comment next to it says why.
- [ ] Everything is in English, except the names that the sources use
      and the Spanish texts of the page and of the research article.
- [ ] Every function has types and documentation, private ones too.
- [ ] Docstrings, comments and functions start with a verb in the imperative.
- [ ] Values with a meaning are constants with a name.
- [ ] Each layer keeps its one job, and imports only go down the layers.
- [ ] New behavior has tests that would fail if the code were wrong.
- [ ] The documents and skills that the change affects are up to date.
- [ ] The checks list no section of the research article to review.
- [ ] New choices of method, rule or limit are in `docs/DECISIONS.md`.
- [ ] No secrets, and no coordinates in the logs.

## Only if the pipeline or the results change

- [ ] The pipeline ran again after the last change that can affect results.
- [ ] `scripts/compare_results.py` was run against `main`.
- [ ] `docs/results/`, `docs/RESULTS.md` and both versions of `docs/RESEARCH.md` are in the same commit as their cause.
- [ ] No figure in the report or the page was written by hand.
- [ ] Effects are only claimed when their interval does not include zero.
- [ ] Nothing was tuned after seeing test results, or `docs/DECISIONS.md` says so.
- [ ] Seeds and versions are fixed, and there are no manual steps.

<!-- Say which figures and conclusions changed. A refactor changes none. -->

## Only if the pipeline, the database or the backend change

- [ ] The tests that need the database pass in `data`, `migrations` and `backend`.
- [ ] Tables change only through a new migration, with its `downgrade`.
- [ ] No migration that is already in `main` was edited.

## Only if the page changes

- [ ] The sites listed in the `check` skill work, without console errors.
- [ ] It works at 390 px, in light and dark mode and with the keyboard.
- [ ] It has no framework, build step or external requests.
- [ ] It does not give investment advice or promise a harvest.

<!-- Add screenshots of the change. -->

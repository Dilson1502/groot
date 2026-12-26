---
name: monthly-update
description: Refresh the open data, repeat the analysis if they changed and review the new results. Use when asked to update the data, run the monthly pipeline or include a new year.
---

# Monthly update

1. Check that the working tree is clean with `git status`, so that the
   differences come only from the data.
2. Run the pipeline in the background. The app stays available meanwhile:

   ```sh
   docker compose run --rm --build -e REFRESH=1 data
   ```

3. Read `data/logs/pipeline.log`:
   - "keeping the previous copy" or "is not available" means that a source
     failed. The report says so too.
   - "already done" in every stage means that no data changed.
4. Compare the tables with the last commit:

   ```sh
   docker compose run --rm --entrypoint python checks scripts/compare_results.py
   ```

5. Read the first section of `docs/RESULTS.md` with `git diff docs/RESULTS.md`.
   Look for conclusions that changed, a new final year, and new outliers or
   uniform adjustments. The `results-auditor` agent can do this review.
   If a conclusion changed, follow the `update-article` skill: the figures of
   the research article change on their own, but its sentences do not.
6. Run the tests that need the database and open the page, as in the `check`
   skill.
7. Report the final year, the sources that failed and the conclusions that
   changed. Commit `docs/results/`, `docs/RESULTS.md`, `docs/RESEARCH.md` and
   `docs/RESEARCH.es.md` only if asked.

If a source changed its format, fix its reader or its class in
`clients/sources`. Do not edit the downloaded files.

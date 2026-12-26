---
name: audit-results
description: Check that the tables, docs/RESULTS.md and the page support what they say, and find conclusions that changed. Use after a run that altered docs/results/, after a change in the report, the models or the validation, and whenever asked whether the results hold.
---

# Audit the results

Do not edit anything during the audit: a figure that looks wrong is a finding,
not something to adjust. Read `docs/DECISIONS.md` first. Then check, with your
own calculations:

1. **Figures.** Take at least ten figures from `docs/RESULTS.md`, from different
   sections, and find each one in its table in `docs/results/`.
2. **Conclusions.** An effect is only stated when its 95% interval does not
   include zero. "No proven improvement" is not the same as "no effect".
3. **Leaks.** No feature uses data from the predicted year or later, except what
   the report declares (the national production of the Federation).
4. **Comparisons.** Both models of a comparison use the same rows. With many
   comparisons, one or two apparent effects are expected by chance.
5. **Changes.** Compare the tables with the last commit:

   ```sh
   docker compose run --rm --entrypoint python checks scripts/compare_results.py
   ```

   Explain which conclusion changed and why: new data, a new year or a change in
   the code.
6. **Rules after the fact.** Look for thresholds, hyperparameters or rules that
   changed after seeing results and are not declared in `docs/DECISIONS.md`.
7. **Page.** The class of a zone is only shown when `crop_validation` supports
   it, and no text promises a harvest or recommends investing.

Report first whether the conclusions hold, then each problem with the figure,
its source and the correct value. Say what you could not check.

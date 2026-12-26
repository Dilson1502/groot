---
name: add-experiment
description: Add a model, a comparison, a validation scheme or a result table to the analysis. Use when asked to try another algorithm or feature block, or to answer a new question with the data.
---

# Add an experiment

Write down the question, the metric and the rule for the conclusion before
seeing any result.

## A new model

1. Write a class with `fit` and `predict` in `data/src/modeling/models`. It must
   be deterministic: use `settings.SEED` and one thread per model. If it is slow
   to train, add `description`, with every setting that can change its
   predictions, so that they are kept (`Repeatable`, in `models/base.py`).
2. Add its `ModelSpec` to `services/experiments/model_specs.py`.
3. Compare it with the baselines on the same rows and the same scheme.

## A new experiment

1. Write a class that follows `base.Experiment` in
   `data/src/services/experiments`: `name`, `tables` and `run`.
2. Use the schemes of `modeling/evaluation/schemes.py`. `FutureYears` is the one
   that resembles real use. Never train with the predicted year or a later one.
   Train through `evaluator.predict` or `training.fit_and_predict`, with all the
   work in one call: it uses the processors better.
3. Compute intervals with `metrics.contribution`, which resamples years and
   municipalities, or with `metrics.ranking_summary`, which resamples
   departments. Rows are not independent.
4. Register its tables in `io/schemas/result_files.py`, with English
   `snake_case` names and columns.
5. List it in `EXPERIMENTS`, in `services/pipeline/pipeline.py`.
6. Add a section to `services/publishing/report/sections.py`. Every figure and
   every conclusion comes from the table, so that it changes with the data.
7. Add its columns and rows to `data/tests/test_outputs.py`.
8. Follow the `check` and `audit-results` skills. Report null results as they are.

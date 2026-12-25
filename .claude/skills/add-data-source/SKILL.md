---
name: add-data-source
description: Add an external dataset to the pipeline, from the download to the comparison of whether it improves the models. Use when asked to include, download or test new open data.
---

# Add a data source

Prefer official open data with municipal codes and several years. The file must
be downloadable without an account.

1. **File name.** Add a constant to `data/src/io/raw_files.py`.
2. **Download.** In `data/src/clients/sources`, write a class that follows
   `base.Source`, or add a task to an existing one.
   - `essential = False` when the analysis can go on without it.
   - `refreshable=True` when the source publishes new versions at one address.
   - `validity_params` for the parameters that force a new download.
   - Give queries a fixed order, so equal data produce an equal file.
   - Choose a validator from `clients/http.py`.
3. **List it** in `clients/sources/catalog.py`.
4. **Reader.** Add a function to `data/src/io/readers` that returns English
   column names and five-digit `code` values. Spanish names stay in this module.
5. **Schema.** Add the field to `SourceData` in `io/schemas/sources.py`, with
   `| None` when it is optional, and read it in `readers/source_data.py`.
6. **Features.** Add a function to `transforms/features/context_blocks.py`. Data
   that change over time enter with a lag of one year: only what is known before
   the harvest is valid.
7. **Block.** Register it in `transforms/features/modeling_table.py`, and give
   it a readable name in `services/experiments/other_data.py`.
8. **Source list of the page**, only if the page shows the data: `_SOURCES` in
   `services/publishing/serving_dataset.py` and `SOURCE` in
   `frontend/src/i18n/es.js` and `en.js`.
9. **Tests.** Check the reader with a small sample, and that the features of a
   year do not change when later data change.
10. Follow the `check` skill, run the pipeline and report the change in R² with
    its interval, also when it is not distinguishable from zero.

---
name: change-served-data
description: Take a new value from the pipeline to Postgres, the API and the page, or change one that is already served. Use when the page or the API must show something that it does not show yet.
---

# Change the served data

Change the layers in this order. Names and units are the same in all of them:
`yield_t_ha`, `elevation_m`, `warming_c_per_decade`.

1. **Table**: `data/src/io/schemas/serving.sql`, with types, keys and
   constraints. The pipeline creates the tables again, so there are no
   migrations.
2. **Rows**: the dataclass in `data/src/io/schemas/serving.py`. Its fields are
   the columns, and the order in `ServingDataset` is the order of the load.
3. **Values**: `data/src/services/publishing/serving_dataset.py`.
4. **Backend input**: `backend/src/io/schemas/dataset.py` and
   `backend/src/io/readers/postgres.py`.
5. **API output**: `backend/src/io/schemas/responses.py` and the service that
   builds it. Business logic goes in `transforms`, not in the routes.
6. **Types of the page**: `frontend/src/types.js`.
7. **Page**: the text in `frontend/src/i18n/en.js` and the view in
   `frontend/src/components`. A chart needs an equivalent table, and a color
   must not be the only sign of a meaning.
8. **Tests** of each part that changed. `data/tests/test_database.py` and
   `backend/tests/conftest.py` have small datasets to extend.
9. Load the data and restart the app:

   ```sh
   docker compose run --rm --build data
   docker compose up -d --build --no-deps backend frontend
   ```

   Changes in the serving schema or in `services/publishing` do not repeat the
   analysis.
10. Follow the `check` skill, including the browser.

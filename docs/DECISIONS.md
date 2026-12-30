# Decisions

What had to be chosen and why. When in doubt, the most conservative option was
taken.

## Data

- **Coffee without unit conversion.** One series says "green" and the other
  "parchment", but since 2013 the EVA total is between 95% and 105% of the
  Federation's total in green coffee.
- **Records multiplied by ~10.** A record is discarded when it is 6 to 15 times
  the same municipality in both the previous and the next year, and at least 5
  municipalities of the department jump in the same year. It only happens in
  coffee, Cundinamarca 2008.
- **Possible errors by a factor of 5.** In 2020, several coffee municipalities
  have about a fifth of their usual yield. It cannot be proved to be an error:
  they are kept and listed in `docs/results/outliers.csv`.
- **Uniform adjustment.** A year is flagged when at least 30% of the
  municipalities change by the same factor (±1%) and that factor is not 1. When
  it is 1, they are copies and are counted apart.
- **Harvest calendar.** It only exists for 2023-2025. Its average is applied to
  every year; departments without a calendar use the national average.
- **Coordinates.** Climate and elevation are those of the municipal seat, not of
  the plots.

## Models

- **Same rows for every model.** Only records with data for the previous year
  are evaluated.
- **Hyperparameters** were set and stored in Git before the first run.
- **Panel with 9 variables** (rainfall, temperature and radiation in three
  phases). The 21 would be redundant with so few years.
- **Placebo:** whole years are shuffled, the same for every municipality. This
  keeps the spatial structure of the climate and only breaks its link with the
  year.
- **National production.** It uses the Federation's production of the year and
  the EVA total of the previous one. To train with years before 2014, when the
  sources differ in level, it uses the yearly change of the Federation itself.
- **Location intervals** resample departments, because nearby municipalities are
  alike.

## Forecast

Written before computing any range or its accuracy. The model was not blind: the
errors of every model in 2013-2025 were already known.

- **Model:** the ridge regression with the history, because it had the lowest
  squared error in future years for both crops and climate added nothing that
  can be proven. It only needs data that exist when the year starts.
- **What is forecast first:** the year after the last one with data, only in
  municipalities with a yield in that last year, which are the ones where the
  model was tested.
- **Range:** the forecast plus the 10th and the 90th percentiles of the errors
  made in earlier test years, by crop. It should contain 80% of the yields. The
  range of a tested year only uses errors of the years before it, and at least
  three of them, so the ranges are tested since 2016.
- **Rule to show it, by crop:** the range contains at least 75% of the yields in
  all the tested years and also since 2019, and the forecast beats repeating the
  previous year, with an interval of the change in R² above zero. Otherwise the
  page says that there is no reliable forecast.

After that test, neither crop met the rule: the range contained 73% of the
yields in coffee and 79% in cocoa, and the improvement over the previous year is
not proven. Two things changed because of it, on 2026-12-25:

- **The forecast is shown anyway,** by decision of the owner of the project, who
  wants people to see the possible values and judge the risk. The page therefore
  gives the percentage that the range really contained in past years, its worst
  year and the comparison with repeating the previous year, instead of
  promising 80%. The original rule stays in the report, with its result.
- **Models that predict the limits are compared.** The candidates give the
  quantiles 10, 25, 50, 75 and 90: ridge plus the quantiles of its earlier
  errors; LightGBM trained for each quantile, with the hyperparameters that the
  project already used; and the same LightGBM with its limits moved by its
  earlier errors, so that they contain what they should (conformalized quantile
  regression). The one with the lowest mean pinball loss since 2016, adding both
  crops relative to the first candidate, is used for both. This was written
  before training the new ones. Choosing among three with the same years makes
  the chosen one look slightly better than it is.
- **Result:** the corrected LightGBM has the lowest loss of the three and
  contains about 80% of the yields in both crops. Its central value still does
  not provably improve on repeating the previous year, so the original rule is
  not met.

### Several years ahead

Written on 2026-12-25, before computing any forecast beyond the next year. The
owner asked for it because the plots last several years.

- **Method:** the chosen one, without comparing others again. Each horizon, from
  one to five years, has its own models: they learn the yield of a year with the
  history that was known that many years before. No forecast feeds another one.
- **Test:** the forecasts start from 2012 on. To forecast a year, the training
  yields and the errors that move the limits are only those already known when
  the forecast is made, with at least three years of errors. This leaves ten
  tested years for the first horizon and two fewer for each one after it.
- **Simple ranges to beat,** at the same horizon and in the same rows: the last
  yield of the municipality plus the quantiles of its earlier errors, and the
  quantiles of all the yields of the country known at the time.
- **Rule, by crop:** a horizon is shown when it has at least four tested years,
  the wide range contained at least 75% of the yields and its pinball loss is
  lower than that of both simple ranges. The forecast stops at the first horizon
  that fails. The fifth year cannot pass yet: it only has two tested years.
- **The page** gives the reliability of each year next to its range. The first
  year stays by decision of the owner even if it did not meet the rule.
- **Result:** two years in coffee and four in cocoa. From the third year on, the
  range of coffee is not better than that of the whole country. The next year of
  coffee does not meet the rule either, because repeating the last yield loses
  less; as it stays anyway, it does not stop the years after it. That detail was
  settled after seeing the result.

### Comparing municipalities

Written on 2026-12-26, before counting any pair. The accuracy of the ranges and
the R² of the central value were already known, but not whether the forecast
orders the municipalities. The page used to say that nobody knows which will
yield more when the ranges overlap, which is almost always, and that does not
help to decide.

- **Question:** how often did the municipality with the higher central value,
  the favorite, really yield more? The overlap of two ranges does not tell it,
  because a bad year affects many municipalities at once.
- **Pairs:** every two municipalities of a crop in the same tested year and the
  same number of years ahead, with the forecasts and the tested years that
  measure the ranges.
- **Ties:** two yields are equal when their two published decimals are. The
  score of a pair is 100 when the favorite yields more, 50 when they tie or have
  the same central value, and 0 otherwise. Guessing gives 50. The page shows the
  percentage of wins, where a tie is not a win.
- **Copied and adjusted figures:** a yield copied from the previous year, or
  changed by the same factor as the rest of the country, keeps the old order
  without measuring it. The main count leaves out the pairs where any of the
  two yields is so. The count with every pair is given too.
- **Size of the difference:** the one between the central values, as a
  percentage of their mean, in five fixed groups: under 5%, 5 to 10%, 10 to
  20%, 20 to 40%, and 40% or more.
- **Simple rule to compare with:** choosing the one with the higher last known
  yield, with 50 points when both are equal.
- **Intervals** of 95% resample years and municipalities at once, because the
  pairs share both.
- **Rule to name a favorite, by crop and year:** the interval of the score is
  above 50 in both counts, and the simple rule is not provably better in the
  main one. Otherwise the page never names a favorite.
- **Rule by group of differences,** in the main count: the favorite is clear
  when it won at least 70% of the pairs, and slight from 60%, in both cases with
  the interval of the score above 50. Otherwise the pair is almost tied.
- **Lower risk:** the municipality with the higher lower limit is called the
  one with less risk only if this holds in past years. In each pair, the higher
  of the two lower limits is the threshold: the other municipality must have
  ended below it more often than the one that has it, with an interval of the
  difference above zero in both counts. The **higher potential** is tested in
  the same way: the municipality with the higher upper limit must have ended
  above the lower of the two upper limits more often than the other.
- **When a rule is not met,** the page leaves out what it would have said and
  only shows the two limits of each municipality.
- **Result:** a favorite can be named in every year that is shown, but the
  advantage is modest, and smaller in cocoa, where most pairs are almost tied.
  Choosing by the last known yield does about as well, and it is
  provably better in the next year, and in the second one of cocoa, when the
  copied and adjusted figures count. The odds therefore tell how much the past
  separates two municipalities, not that the model adds something. Lower risk is
  not proven for the fourth year of cocoa, nor higher potential for the second
  year of coffee. No rule was changed after seeing this.
- **Limits:** the same years serve every pair, so a few tested years weigh a lot
  and the intervals of the longest horizons are too narrow. The odds are those
  of all the pairs with a similar difference, not of the two chosen
  municipalities. They speak of reported municipal means, not of plots.

## Profit calculator

Written on 2026-12-30. The person types the expenses of a year and a selling
price, and the page multiplies the forecast by that price.

- **Unit of coffee.** The yields are in green coffee, as explained above, but the
  growers sell dry parchment and know that price. Each ton is turned into
  parchment with the factor 94: 94 kg of parchment give 70 kg of green coffee,
  the reference that the Federation uses for its price. Without it the income
  would be about a quarter lower. The real factor of a lot depends on its
  quality.
- **Unit of cocoa.** Both series of the EVA say "dry beans", which is what is
  sold, so nothing is converted.
- **Tons or kilos** in both crops, and no other unit: the load that buyers use
  is not the same in every region.
- **Only the expenses of the year,** without what the planting cost. The
  forecast reaches two years in coffee and four in cocoa, which is not enough to
  tell when a new planting pays back.
- **The three cases** are the lower limit, the central value and the upper limit
  of the forecast. The expenses stay the same in all of them, although picking
  less also costs less, so the loss of a low harvest may look larger than it is.
- **What it does not know:** the yield is the average of the municipality, not of
  the plot, and the price is the one that the person types. The page does not
  predict prices, look for the exchange rate or suggest a price. It always shows
  how often the forecast was right and its worst year, and it is not offered for
  a forecast without a test.
- **Privacy.** The figures stay in the memory of the page. They are not sent or
  stored, and are lost when it is closed.

## App

- **The rule to show a zone changed after seeing results.** The original one,
  stored in the first commit, required order (Spearman interval above zero) and
  level (R² above zero) when training with 2007-2018 and evaluating in
  2019-2025. Coffee meets the first and not the second. Since the app only
  classifies as low, medium or high, it now requires only the order, and warns
  that the tons of the zone describe what was observed. The
  forecast is apart. With the original rule no class would be shown, for coffee
  or for cocoa.
- **The chosen municipality rules.** The page always asks for one, and its
  history, forecast and climate are the ones shown. The coordinates of the plot
  are optional: they only change the level of the zone and the elevation. When
  the seat of another municipality with the crop is nearer, the page asks
  whether to change, because the app does not include municipal borders and
  cannot know. The API still accepts coordinates without a municipality, and
  then uses the one with the nearest seat.
- **The map only shows where the place is.** Touching it used to give a point
  without a municipality, which left the lists empty.
- **Each crop has its own comparison,** of up to four municipalities. The yields
  of coffee and cocoa cannot be compared, so the page never mixes them. It
  compares municipalities, not plots: the level of the zone is that of the seat,
  and no coordinates are stored in the browser.
- **The comparison says who would yield more, and who risks less,** instead of
  warning that the ranges overlap. The times out of ten are rounded down. With
  three or four municipalities, it compares the two with the highest central
  values, orders the list by that value and names the one with less risk and the
  one with more potential. The figures of the test open on request.
- **Short page, details on request.** The page shows the range of the forecast,
  how often it was right and its worst year; each figure opens its explanation.
  What limits the reliability is never only in the details.
- **Default location of a municipality:** the coordinates of DIVIPOLA. They are
  those of the municipal seat, not of the geographic center: on 2026-12-25 the
  1,122 points were equal to the ones that DANE publishes for the seats in its
  list of populated places (`xaxy-8nri`). The page says so, and does not present
  the elevation of the seat as the one of the plot.
- **Expected range:** from the 10th to the 90th percentile of the ten
  neighboring municipalities.
- **Simplified outline:** points less than 10 km from a municipal seat are
  accepted even when they fall outside the outline.

## Monthly update

- **Final year from the data.** It is the last EVA year with at least 80% of the
  records of the previous one. A partly published year is ignored until it is
  complete.
- **Climate only up to that year.** Later climate is not used: there is no yield
  to explain yet.
- **Truncated files.** A new version below 70% of the previous size is discarded
  and the previous copy is kept.
- **2007-2018 and the 2019 break are fixed**, because they mark the change of
  reporting system. The new period grows with every published year.

## Architecture

- **Four parts: `data`, `database`, `backend` and `frontend`.** Each one builds
  from its own folder and they share no files: the migrations define the tables,
  the pipeline loads them, the backend reads them and the page asks the backend.
- **Migrations with Alembic, in plain SQL.** Only the `database` folder changes
  the structure of Postgres. The first migration accepts the tables that the
  pipeline created before the migrations existed, so no data are lost.
- **Postgres holds what the app needs:** municipalities, rainfall, yields,
  suitability, forecasts, validation results and sources. The predictions of
  every model in past years (more than 700,000 rows) stay only in
  `docs/results/`, because no query of the app uses them. The forecast of the
  next year is computed by the pipeline and stored: it only changes when the
  data change, so the backend has no model.
- **Full replacement in one transaction.** The dataset is small (about 41,000
  rows) and a new version of the EVA may correct any year, so every load replaces
  all the rows. Readers see the old data or the new, never a mix, and a
  failed load keeps the previous data.
- **Backend.** Assessing a site compares it with every municipality, so the
  backend keeps the data in memory and reads Postgres again when the pipeline
  publishes. Its connections are read-only.
- **One environment in the cloud, deployed by tags.** Pull requests and merges
  only check; a tag `v*` on `main` deploys. Development stays local, so the
  infrastructure is not duplicated.
- **Only what changed is deployed,** compared with the last release that was
  deployed, not with the previous tag: a failed release is not forgotten.
- **GitHub Actions applies the migrations,** before the backend and with the
  public address of the database, over TLS. A failure stops the release.
- **Each release publishes its images** in GitHub Container Registry, so that
  anyone can run the code of a version without building it. It runs next to
  the deployment, once the checks pass, so neither waits for the other or stops
  it: a version can have images even if its deployment failed. Railway keeps
  building its own images. There is no `latest` tag: a version always has to be
  named.
- **The pipeline does not run in the cloud.** It downloads 2 GB and takes 22
  minutes. A script copies the tables of the local database, instead of running
  the pipeline against production: its finished stages are remembered per
  computer, so it could skip the load of the second database.
- **Each stage knows what it depends on.** Its version summarizes the module that
  runs it and everything that it imports, found by reading the imports, plus
  Python and every installed library, its data and the files of earlier stages
  that it reads. Nobody keeps a list that could be out of date, and an import
  that cannot be followed is an error. Comments, docstrings and format are left
  out, because they cannot change a figure. A stage is also repeated when its
  tables are not the ones that it wrote, as after changing the branch in Git.
- **The predictions of the slow models are kept,** never the models. Their name
  summarizes the code of the model, its settings, the libraries and every value
  of the training and the predicted rows, so they are the same that training
  again would give. It avoids repeating a training that two experiments share,
  or all of them after a change in how the results are measured. `FORCE=1`
  deletes them first.
- **Railway is configured in its page, not in files.** Its `railway.toml` is
  deprecated and new services cannot use it.
- **The deployment uses a workspace token of Railway,** because Railway only
  lets verified accounts create project tokens. It reaches every project of the
  workspace, not only this one, so the workflow names the project and the
  environment. A project token would be safer: prefer it once the account is
  verified.
- **The coordinates travel in the body,** with POST, although the assessment
  changes nothing: servers and hosting platforms log the addresses, and the
  coordinates may point to someone's land.
- **Everything is in English:** code, documents, report, and the names,
  columns and values of the tables. Only the names that the Colombian sources
  use for their columns and values stay in Spanish, inside the modules that
  query and read those sources.
- **The research is also in Spanish,** by request of the owner, because its
  readers are organizations in Colombia. The pipeline fills both versions with
  the same tables, so their figures cannot differ. The English sentences of the
  code are the keys of the Spanish ones, and a test fails when one is missing.
- **A program cannot tell whether the text is still true.** The checks fail when
  the English text changed and its translation was not reviewed. When only the
  code under a section changed, they list the section without failing, because
  most changes of the code do not alter what the article says.
- **The page is in Spanish and in English.** Its readers are mostly in Colombia,
  so it starts in Spanish, whatever the language of the browser. The person can
  change it, the browser remembers it, and `?lang=en` in the address shares the
  page in English. Each language has one file with the same texts in
  `frontend/src/i18n`, and the API only returns codes, never sentences.
- **Google style, enforced by tools.** `ruff` (80 columns, docstrings, imports),
  `mypy --strict`, Prettier, ESLint and TypeScript over JSDoc comments,
  ShellCheck and shfmt. Two checks of our own cover what they do not: every
  function documents its arguments and its return, also the private ones, and
  there is no Spanish. Prettier replaces the four-space continuation of the
  Google JavaScript guide with two spaces, as the formatter that Google
  publishes (`gts`) does.
- **Types without a build step.** The JavaScript has its types in comments, so
  the browser runs the same files that `tsc` checks.
- `data/requirements.txt` also includes `pytest`, to run the tests in the same
  image. `matplotlib` and `statsmodels` are pinned as requested, although the
  code does not import them.

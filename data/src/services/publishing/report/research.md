# What open data can say about coffee and cocoa yields in Colombia

*Also in [Spanish](RESEARCH.es.md).*

## Abstract

Whoever plants coffee or cocoa in Colombia decides for many years, with public
data that are spread over many portals. This work joins {valid_records} yearly
yields of municipalities, between {first_year} and {last_year}, with climate,
soils, suitability, prices, credit and national production, and tests what they
can predict. The tests use years and places that the models had not seen, and
compare every model with simple rules such as repeating the previous year.
About climate, {climate_short} About location, {location_short} The next years
can only be forecast as a range, which is shown with how often it was right in
past years. The audit of the yields finds many values that are copied or
adjusted, which limits any model. A web application shows the history, the
ranges and their reliability for each municipality.

## About this document

It tells the whole path from the public data to the web application: where each
dataset comes from, how it was cleaned, what was decided and why, which
algorithms were used, how they were tested, what they cannot say and what could
come next. No knowledge of statistics or of the code is needed. The terms are
explained at the end.

The pipeline writes this document, its Spanish version and
[RESULTS.md](RESULTS.md), so every result comes from the delivered tables. The
full tables are in `results/`, and the short list of choices is in
[DECISIONS.md](DECISIONS.md).

The organizations named here published the data. They did not take part in this
work and do not endorse its conclusions.

## Main findings

- **What was studied:** the yield of coffee and cocoa, in tons per hectare, of
  the municipalities of Colombia between {first_year} and {last_year}. After
  the cleaning there are {valid_records} records: {valid_coffee} of coffee and
  {valid_cocoa} of cocoa.
- **What was asked:** how much climate adds to a prediction, which other open
  data help, whether location helps to choose where to sow, and between which
  limits the yields of the next years may fall.
- **How it was tested:** with years or places that the model had not
  seen, against simple rules, and with intervals. An effect only counts when its
  95% interval does not include zero.
- **Climate:** {climate_short}
- **Other data:** {other_short}
- **Location:** {location_short}
- **Forecast:** {reach}
- **Two municipalities:** the forecast provably orders them better than guessing
  in: {comparison_supported}. Against choosing the higher last known yield,
  {comparison_verdict}
- **The main limit is the data.** Many municipal yields repeat the previous year
  or change by the same factor in the whole country. Section 4 measures it.

## 1. Context and questions

Coffee and cocoa are permanent crops: a plot takes years to pay back, so a wrong
choice of place is expensive. The country publishes useful data about them, but
each dataset has its own portal, format and codes, and it is hard to know how
much each one helps to predict a yield. It is also easy to promise too much: a
model can look accurate only because it was tested with data that it already
knew.

This work joins the sources and asks:

1. If the past yields of a municipality are known, does climate improve the
   prediction of a future year?
2. Do soils, suitability, prices, credit, technology or national production
   improve it?
3. If the past yields of a place are not known, do its neighbors or its location
   tell whether it is a good zone?
4. Can the next years be forecast, and how often is that forecast right?
5. Of two municipalities, can the forecast tell which one will yield more?

The unit of study is a crop in a municipality in a year. Nothing here describes
a farm or a plot.

## 2. Sources

| Data | Published by | What it gives | Dataset |
| --- | --- | --- | --- |
| EVA 2007-2018 | Ministry of Agriculture | Planted and harvested area, and production, by municipality and year | `2pnw-mmge` |
| EVA since 2019 | UPRA | The same, with the new reporting system | `uejq-wxrr` |
| Harvest calendar | UPRA | Share of the harvest in each month, by department | `6nv9-uruw` |
| Suitability for coffee and for cocoa | UPRA | Hectares of each class, by municipality | `kwvf-nwea`, `jdjx-qer4` |
| DIVIPOLA | DANE | Codes, names and coordinates of the municipal seats | `gdxc-w37w` |
| Soil analyses | AGROSAVIA | Laboratory results: pH, organic matter and nutrients | `ch4u-f3i5` |
| Farm credit | FINAGRO | Credit paid out for each crop, since 2020 | `jjvv-55ck` |
| Coffee statistics | Coffee Federation (FNC) | Monthly national production, domestic price, and area by department and technology | [Page](https://federaciondecafeteros.org/wp/estadisticas-cafeteras/) |
| World prices | World Bank | Monthly prices of arabica coffee and cocoa | [Page](https://www.worldbank.org/en/research/commodity-markets) |
| POWER | NASA | Monthly climate at each municipal seat, in cells of about 50 km | [API](https://power.larc.nasa.gov/docs/services/api/) |
| CHIRPS v3 | Climate Hazards Center | Monthly rainfall, in cells of about 5 km | [Images](https://data.chc.ucsb.edu/products/CHIRPS/v3.0/) |
| ONI | NOAA | Index of El Niño and La Niña | [File](https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt) |
| SRTM | OpenTopoData | Elevation of each municipal seat | [API](https://www.opentopodata.org/) |
| Outline of Colombia | Natural Earth | Border for the map, not used by the models | [Page](https://www.naturalearthdata.com/) |

The codes of the last column are datasets of
[datos.gov.co](https://www.datos.gov.co). Open one with
`https://www.datos.gov.co/d/` followed by its code.

NASA POWER gives seven variables: rainfall, mean, highest and lowest
temperature, relative humidity, solar radiation and moisture of the soil at the
roots.

## 3. How the data were obtained

- **By program, never by hand.** Each source has its own class, with its address
  and its query. The first run downloads about 2 GB.
- **Only what is needed.** The portal filters both crops and adds up the
  suitability areas, so the heavy polygons are not downloaded.
- **Every answer is checked.** An error page or a file of another type is
  rejected. Each request is tried up to five times, with longer
  waits.
- **The previous copy is kept** when a source fails or arrives with less than
  70% of its previous size, and the report says so.
- **The final year comes from the data.** It is the last year of the EVA with at
  least 80% of the records of the year before. Climate is only downloaded up to
  that year.
- **Missing sources.** The analysis stops without the yields, the climate of
  NASA or the coordinates. It can go on without soils, credit, world prices or
  CHIRPS, and the report names the missing ones.

{download_problems}

## 4. Cleaning and quality of the yields

### Joining both series

The EVA have two series with different columns. They were joined like this:

1. The columns get common names, and coffee and cocoa get one name each.
2. The old series drops the first zero of some municipal codes. Every code is
   completed to five digits, because the code is what joins all the sources.
3. Areas and production become numbers. What is not a number stays missing.
4. A municipality may only appear once per crop and year. If one is repeated,
   the program stops instead of choosing.
5. The yield is calculated again as production divided by harvested area. The
   published yield is not used.

### Units of coffee

The old series says "green coffee" and the new one, "parchment", which would be
a different weight. The totals were compared with those of the Federation, in
green coffee. Since 2013 the EVA give between {ratio_low_since} and
{ratio_high_since} times that figure, before and after the change of name. No
conversion was applied, because it would have created a false jump. In
{first_year}-2012 the EVA gave between {ratio_low_before} and
{ratio_high_before} times that figure, so those years differ in level.

### Records that were discarded

{total_records} records were read and {excluded_records} were discarded, which
is {excluded_pct}%. The first reason that applies is the one that counts:

{excluded_table}

- **Yields multiplied by about 10.** A record is discarded only when it is 6 to
  15 times the yield of the same municipality in both the year before and the
  year after, and at least five municipalities of the department jump at once.
  An isolated jump may be real, so it stays. Found in: {scale_cases}.
- **Maximum.** Records above {max_yield} t/ha would be discarded. Records
  discarded only by this limit: {above_maximum}.
- Nothing was filled in or smoothed. A discarded record is a year without data.

### Problems that were kept and measured

These records cannot be proved wrong, so they stay, but they limit what anyone
can learn from the data:

- **Repeated values.** On average over the years, {repeats_coffee}% of the
  municipalities with coffee and {repeats_cocoa}% of those with cocoa report the
  same yield as the year before. The highest year was {repeats_worst}. A copied
  value makes "it will be the same as last year" look like a good prediction.
- **Uniform adjustments.** In some years at least 30% of the municipalities
  change by the same factor (±1%): {adjusted_years}. That looks like a
  correction applied to everyone, not like the harvest of each place. The
  analysis is repeated without those years.
- **Change of system in 2019.** The correlation with the year before falls to
  {correlation_2019_coffee} in coffee and {correlation_2019_cocoa} in cocoa,
  while in the other years it averages {correlation_coffee} and
  {correlation_cocoa}. A real change cannot be separated from a change of
  method, so the page and the tests treat both periods apart.
- **Very low values.** {outliers} records are below 30% of the lower of the
  years around them. They are listed in `results/outliers.csv`.

`results/audit_by_year.csv` has these measures for each crop and year.

### Cleaning of the other sources

- **NASA POWER:** the code -999 becomes missing, the yearly mean that comes as
  month 13 is left out, and rainfall goes from mm per day to mm per month.
- **CHIRPS:** the value is the one of the cell that contains the municipal seat.
  Negative values become missing.
- **Harvest calendar:** it only exists for 2023-2025. Its average is used for
  every year, and departments without a calendar use the national average.
- **Soils:** a result below the detection limit, such as "<3.87", counts as half
  of the limit. A pH outside 3 to 10 becomes missing. Each municipality gets the
  median of its samples only when it has at least five. They are matched by
  name, without accents or capitals, because that source has no codes.
- **Suitability:** hectares become the percentage of the area in each class.
- **Coffee Federation:** thousands of 60 kg bags become tons. Its department
  names are matched with the official ones.

## 5. From the data to the variables

Each row describes a municipality in a year only with what was known before its
harvest. The exception is the climate of the year itself, which was given to the
models on purpose: if not even the real climate helps, a climate forecast is
unlikely to.

- **History:** the yields of the last three years, their mean, the mean and
  the spread of all the earlier years, how many there are, the area of the year
  before, and the coordinates and elevation.
- **Climate by phase:** the months before the harvest are grouped in flowering,
  filling and harvest. In coffee they are 8 to 10, 2 to 7 and 0 to 1 months
  before; in cocoa, 5 to 7, 1 to 4 and the month itself. The harvest calendar of
  the department gives the weight of each month.
- **Anomalies:** each climate variable is compared with the mean and the
  deviation of the same month and place in 1991-2006. Those years are earlier
  than the yields, so they reveal nothing about them.
- **El Niño and La Niña:** the ONI, grouped by the same phases.
- **Data that change every year,** such as credit, prices and technology, enter
  with the value of the year before.
- **Rows:** only municipalities with a yield in the year before. Every model is
  compared on the same rows, {pairs} between both crops.

## 6. Algorithms

| Algorithm | What it does | Why it is here |
| --- | --- | --- |
| Previous year, historical mean | Repeat a known value | Any model must beat them to be worth using |
| Ridge regression | Adds up the variables with moderate weights | Simple, and stable with variables that are alike |
| LightGBM | Joins many small decision trees, each correcting the ones before | Finds curves and combinations that a sum cannot |
| Panel with fixed effects | Compares each municipality with itself | Separates the effect of climate from that of the place |
| Ten nearest municipalities | Averages the neighbors | Works in places without data and is easy to explain |
| Quantile LightGBM with conformal correction | Predicts limits instead of one value | Gives the ranges of the forecast |

The hyperparameters were set and stored in Git before the first run, and were
not tuned afterwards. LightGBM has {trees} trees of {leaves} leaves, with at
least {min_leaf} records in each leaf and a learning rate of 0.03. Ridge has a
penalty of {ridge_alpha}. A simpler and a more complex variant of each one check
that the conclusions do not depend on that choice. The seed is fixed, and no
model is stored. The appendix has the variables, the years, the combinations and
the number of models of each experiment.

### How the limits of the forecast are calculated

1. Five LightGBM models learn the quantiles 10, 25, 50, 75 and 90 of the yield
   with the history.
2. They forecast past years as if those had not happened yet.
3. The distance between those limits and what really happened tells how much to
   widen or narrow them. This is conformalized quantile regression.
4. The result is a wide range that should contain {nominal}% of the yields, a
   narrow one for {inner_nominal}%, and a central value.

Each number of years ahead has its own models, trained with what was known that
many years before. No forecast is used to make another one.

## 7. How it was tested

- **Future years.** To predict a year, the model only trains with the years
  before it. The tested years are {first_test_year}-{last_year}. This is the
  main test, because it is the real situation of someone who decides.
- **Unseen places.** Whole municipalities or whole departments are left out,
  with and without their own history.
- **Random split, as a warning.** Mixing all the rows lets the model see other
  municipalities of the same year. R² of LightGBM with climate only:
  {random_split}. A study that only reports the random split would promise much
  more than it can give.
- **Placebo.** The same model receives the climate of other years. If the real
  climate does not beat the shuffled one, it brings no information.
- **Intervals.** They come from 2,000 repetitions that draw years and
  municipalities again. The records of one year are not independent, and
  ignoring that would give intervals that are too narrow. For location, whole
  departments are drawn.
- **Doubtful years.** The tests are repeated without 2019 and without the years
  with a uniform adjustment.

R² tells how much of the differences is predicted: 1 is perfect, 0 is the same
as always giving the mean, and it can be negative.

## 8. Results

### Climate

{climate}

{climate_placebo}

This does not mean that climate does not affect the crop. It means that, with
the climate of the municipal seat and yields reported by municipality, it does
not improve the prediction of a future year in a way that can be proven. When a
place is left out but its year is known, climate can help more, because it tells
whether that year was good or bad. Those tests are in
[RESULTS.md](RESULTS.md).

### Other open data

{other_data}

### Location

{location}

### Forecast of the next years

{forecast}

The years that are tested the same way, and which of them the app shows:

{horizons}

The range widens with the years: that is how it keeps its share. The percentage
is an average. In a bad year for the whole country, many municipalities leave
their range at once, which is why the worst year is always given too.

A year is shown when it has at least {min_tested_years} tested years, its range
contained at least {min_coverage}% of the yields, and it is better than two
simple ranges: the last yield with its past errors, and the yields of the whole
country. The next year is always shown, by decision of the owner of the project.
Only municipalities with a yield in the last year have a forecast.

### Which of two municipalities would yield more

The ranges of two municipalities almost always overlap. That alone does not say
who will yield more, because a bad year affects many municipalities at once. So
the question was tested directly with past years:

1. Every two municipalities of the same crop and tested year are a pair. The
   favorite is the one with the higher central value.
2. A pair scores 100 when the favorite yielded more, 50 when both tied and 0
   otherwise. Guessing gives 50.
3. The main count leaves out the pairs with a yield copied from the previous
   year or adjusted like the rest of the country, because those figures keep the
   old order without measuring it. A second count has every pair.
4. The simple rule to compare with chooses the municipality with the higher last
   known yield.

The questions and the rules were stored in Git before counting any pair. In the
main count:

{comparison_table}

Against the simple rule, {comparison_verdict}

- The forecast is provably better in the main count: {comparison_better}.
- The simple rule is provably better in the main count: {comparison_worse}.
- The simple rule is provably better with every pair: {comparison_worse_all}.

A favorite is named when its score is provably above 50 in both counts and the
simple rule is not provably better in the main one. It is clear when it won at
least {min_clear}% of the pairs with a similar difference, slight from
{min_slight}%, and otherwise the two are almost tied.

The limits of the ranges are tested in a similar way. The municipality with the
higher lower limit is said to have less risk, and the one with the higher upper
limit to have more potential, only where past years prove it. Lower risk is not
proven for: {no_lower_risk}. Higher potential is not proven for:
{no_potential}.

The pairs share years and municipalities, so there is much less evidence than
their number suggests. With few tested years, the intervals of the longest
horizons are too narrow. The tables by size of the difference are in
[RESULTS.md](RESULTS.md).

## 9. Choices made after seeing results

A test is only worth as much as the rules set before it. These changed later:

- **Zones of the page.** The first rule asked the neighbors to get both the
  order and the level of the yields right. Coffee gets the order and not the
  level. The page now only asks for the order. It says low, medium or high, and
  warns that the tons of the zone describe the past.
- **Forecast of the next year.** With the first method and rule, neither crop
  could be shown. Three methods were then compared, with a criterion written
  before training them. The owner decided to show the forecast with its real
  percentage of success next to it.
- **Choosing among three methods** with the same years makes the chosen one look
  slightly better than it is.
- **Several years ahead.** The method and the rule were stored in Git before the
  test. Only one detail was settled later: the next year of coffee, which does
  not meet the rule, does not stop the second one.

## 10. The web application

### What it does

Someone chooses a crop and a municipality, by its name or its department. The
application answers with a short page, and each figure opens its explanation:

- **The level of the zone,** low, medium or high, from the ten nearest
  municipalities with the crop. It is only shown for a crop when the test of
  location supports it. Otherwise the application says that it does not know.
- **The forecast** of the next years as a range, always with how often such
  ranges were right and their worst year.
- **The history** of the yield of the municipality, in the same chart, and a
  label of the quality of its data.
- **The surroundings:** suitability of UPRA, monthly rainfall, and the warming
  observed, also given as the change of elevation that equals it.
- **A comparison** of up to four municipalities, with their histories and
  forecasts in one chart. It tells how often, in past years, the favorite of
  pairs with a similar difference yielded more, and which one has less risk,
  only where the tests support it. Each crop has its own comparison, because the
  yields of coffee and cocoa cannot be compared.
- **A profit calculator.** The person types the hectares in production, the
  expenses of the year and the selling price, in pesos or dollars. The
  application answers with the profit of the low, the central and the high
  harvest of the forecast, the lowest price that covers the expenses, and how
  often the forecast was right. Coffee is converted from green to dry parchment,
  which is what the growers sell. The calculation uses the average of the
  municipality, it does not predict prices, and it is not investment advice. The
  figures never leave the browser.

The coordinates and the elevation of a plot are optional. They only change the
level of the zone and the elevation that is shown. The history and the forecast
are always those of the chosen municipality. If the seat of another one is
nearer, the application asks whether to change, because it does not know the
municipal borders.

It works in Spanish and in English, on a phone, in light and dark mode and with
the keyboard.

### How it is built

```mermaid
flowchart LR
  sources[Public sources] --> data[Pipeline: download, cleaning, models]
  data --> tables[Result tables and documents]
  data --> database[(Postgres)]
  database --> backend[API]
  backend --> frontend[Web page]
```

| Part | Technology | Job |
| --- | --- | --- |
| `data` | Python, pandas, scikit-learn, LightGBM | Downloads, cleans, trains, tests and loads the database |
| `database` | Postgres, Alembic | Defines the tables with migrations |
| `backend` | FastAPI | Reads the database and assesses a site |
| `frontend` | HTML, CSS and JavaScript, without a framework | Shows the answer |

- **No model runs in the application.** The forecasts only change when the data
  change, so the pipeline calculates them once and stores them. An answer is
  fast, and it comes from a method that was tested.
- **The data are replaced at once.** Someone who is reading sees the old version
  or the new one, never a mix.
- **Mistakes are explained.** If a point is not in Colombia, the application
  suggests the usual cause: swapped coordinates or a missing minus sign.
- **Privacy.** Coordinates may point to someone's land. They are not stored, in
  the server or in the browser, nor logged, and they never travel in an address.
- **No advice.** It does not recommend investing or promise a harvest.
- **Checks.** Each change passes tests of the style, the types, the language,
  the calculations, the database and the whole application.

## 11. What each organization can take from this

- **UPRA and the Ministry of Agriculture.** The audit gives, by crop and year,
  the share of municipalities that repeat or adjust their yield, and the list of
  doubtful records. Publishing whether each figure was measured, estimated,
  copied or adjusted, and what changed in 2019, would make the EVA far more
  useful for predicting.
- **Coffee Federation.** Its monthly production is known before the EVA and can
  correct the national level of a year. Open yields by municipality, age and
  variety would allow the test that is missing here.
- **AGROSAVIA and FINAGRO.** Soils and credit did not show a provable
  improvement when they were aggregated by municipality. With results by plot,
  or more years of credit, the question can be asked again with the same code.
- **Local governments, associations and technical assistance.** The range of
  each municipality is a reference to compare a farm with, not a target. The
  width of the range is as important as its center.
- **Researchers.** The gap between the random split and the future years, the
  placebo and the baseline of repeating the last year are checks that any study
  with the EVA can copy.

## 12. Limits

- The yields are municipal estimates that someone reported. They are not
  measurements in plots, and the reasons for the repeated values are not
  documented.
- There are {n_years} years of yields and {n_test_years} for testing. The
  climate of a year is similar in much of the country, so there are fewer
  independent cases than rows.
- The climate and the elevation are those of the municipal seat. In the
  mountains, a farm may be much higher or lower.
- No open data by municipality and year were found about the age and variety of
  the plants, which matter a lot. Pests, renewal and fertilization were not
  studied either.
- The odds between two municipalities are those of all the pairs with a similar
  difference, not of those two. They speak of reported means, not of plots.
- A high yield says nothing about costs, quality, prices or profit. The
  calculator of the application only knows the expenses and the price that the
  person types, and applies them to the average of the municipality.
- The past reliability of a range does not guarantee the future one, above all
  if the reporting system changes again.

## 13. Future steps

None of these has been done. They are ordered by how directly they attack the
limits above.

1. **Better yields.** Get measurements of real plots, from cooperatives,
   research centers or voluntary producers, with the date, area, elevation, age
   and variety. Even a small sample would help to see how far the municipal
   figure is from the field.
2. **Understand the reported values.** Ask those who produce the EVA why values
   repeat or change by the same factor, and mark them at the source.
3. **Climate where the crop is.** Replace the climate of the municipal seat with
   that of the areas that UPRA classifies as suitable, at their elevation, with
   finer grids or weather stations.
4. **Satellite images.** Vegetation indices could describe each year of the crop
   without depending on what is reported. Coffee and cocoa under shade are hard
   to recognize, so this needs reference plots first.
5. **Better limits in bad years.** The errors come together in the same year.
   Models with an effect for the whole country, or limits that react to it,
   could improve the worst years, which are the weak point of the forecast.
6. **More horizons.** Each new year of the EVA adds a test. The rule already
   decides by itself whether the application can show one more year.
7. **From yield to decision.** The calculator covers one year with the figures of
   the person. Measured costs, the range of the prices, quality and the years
   without harvest after planting are needed to speak about the risk or the
   profit of a new planting.
8. **Test with people.** See whether producers and technicians understand a
   range and its reliability, and what they decide with them.
9. **Other crops.** The EVA cover many more. The code separates each source,
   model and test, so another crop is mostly new settings and a new audit.

Any new idea should follow the same order: write the method and the rule, store
them, and only then look at the result.

## 14. How to repeat it

Only Docker is needed. `docker compose up --build` downloads the data, repeats
the analysis, writes the tables and this document, and opens the app. The
versions of the programs and the seed are fixed. A new year of the EVA is added
without changing the code. The usage is in [README.md](../README.md).

## Appendix: training in detail

This appendix is for whoever wants to follow or repeat the training. The paths
are inside `data/src`. The whole analysis has about {total_fits} trainings. No
model is stored, but the predictions of the slow ones are. They are used again
only when the code of the model, its settings, the libraries and every value of
the data are the same, so the result is the one of training again.

### Rows

There are separate models for coffee and cocoa. The target is the yield in tons
per hectare, without transforming it, and every row weighs the same. A row needs
a yield in the year before, so the first year of the series only serves as
history.

{samples_table}

### Variables of each block

| Block | Variables | Which ones |
| --- | --- | --- |
| History | 12 | Yield of one, two and three years before; mean of those three; mean and standard deviation of all the earlier yields; number of earlier records; logarithm of the harvested and of the planted area of the year before; latitude, longitude and elevation |
| Location | 3 | Latitude, longitude and elevation. They are also in the history |
| Climate | 21 | Seven variables of NASA POWER in three phases (flowering, filling and harvest): rainfall, mean, maximum and minimum temperature, relative humidity, solar radiation and soil moisture |
| ENSO | 3 | ONI in the three phases |
| Mean climate of the site | 7 | Mean of each variable of NASA POWER in 1991-2006 |
| CHIRPS rainfall | 3 | Rainfall in the three phases |
| Suitability | 5 | Percentage of the area in each class of UPRA: high, medium, low, unsuitable and excluded |
| Soils | 7 | Median of pH, organic matter, phosphorus, aluminum, calcium, magnesium and potassium |
| Credit | 1 | Credit of the year before for each harvested hectare |
| Prices | 2 in coffee, 1 in cocoa | World price of the year before against the mean of the three years before it, as a difference of logarithms. In coffee, also the domestic price |
| Technology | 2, only in coffee | Share of traditional and of aged plantations in the department, the year before |

The panel with fixed effects only uses 9 climate variables: rainfall, mean
temperature and radiation in the three phases. The code is in
`transforms/features` and `transforms/climate`.

### Hyperparameters

{lgbm_table}

The rest is the same in the three versions of LightGBM: learning rate of 0.03,
80% of the rows and 80% of the variables drawn for each tree, and an L2 penalty
of 5. There is no early stopping. It handles the missing values by itself.

Ridge fills in each missing value with the median of its training rows, then
standardizes the variables, and has a penalty of {ridge_penalties}. The medians
and the scales are learned only from the training rows.

No hyperparameter was searched for with the data. The variants are only used to
check the conclusions about climate. The code is in
`modeling/models/learners.py`.

### Which rows train and which are tested

In the main test, each year is predicted by models that only saw the years
before it:

{years_table}

All the tests of climate, with the models that are trained in each split. The
simple rules are not listed because they learn nothing:

{schemes_table}

- **Unseen municipalities:** they are shuffled and divided into five groups.
  Each group is tested once with models trained with the other four.
- **Unseen departments:** each one is tested with models trained with the rest.
- **Random split:** the rows are shuffled and divided into five groups.
- "With its own history" keeps the past yields of the place as variables.
  "Without history" only gives its location, and climate in some models.
- These tests, except the first one, mix past and future years. They answer
  about places, not about the future.

The code is in `modeling/evaluation/schemes.py` and
`services/experiments/model_specs.py`.

### Combinations of each experiment

- **Climate:** each model is trained without and with climate on the same rows.
  Ridge receives history, or history and climate. LightGBM also receives the
  ENSO with the climate. LightGBM with only climate, its mean in the site and
  the ENSO, and the panel, are trained too.
- **Retrained:** the future years are repeated without 2019, and also without
  the years with a uniform adjustment. They are removed from the training and
  from the test. The adjusted years are: {retrained_years}.
- **Variants:** the same comparison in future years, with the two variants of
  ridge and the two of LightGBM.
- **Placebo:** LightGBM with history, climate and ENSO in future years, once
  with the real climate and {placebo_repetitions} times with whole years of
  climate shuffled, in training and in the test.
- **Other open data:** ridge and LightGBM in future years with the history
  alone, and with the history and one block at a time. Blocks are not combined.
- **National production,** only in coffee and testing one year less: ridge and
  LightGBM with the history alone, with the production of the full year, with
  the one until September, with climate, and with the full year and climate. The
  rule that corrects the last yield needs no training.
- **Location:** the target is the mean relative yield of each municipality with
  at least three years of data. Ridge and LightGBM with the location, and
  LightGBM also with suitability and mean climate. Municipalities are left out in
  ten groups, and departments one by one. This is repeated in four combinations
  of periods: all the years; until 2018; since 2019; and training until 2018 to
  predict since 2019, which is the decisive one.
- **Next year:** the three methods use the history. One is ridge; the other two
  share five LightGBM models, one for each quantile.
- **Several years:** five LightGBM models for each number of years ahead and
  each tested year, and five more, with every known year, for each forecast that
  is shown.

A tested range also needs at least three earlier years of errors to be
corrected, so it starts later than the forecasts:

{horizon_years_table}

### How many models are trained

{fits_table}

Some of them are the same model in another experiment, and it is trained only
once. The number of location is approximate, because the departments with enough
data change with the period. Apart from these, the panel of section 6 is also
fitted to all the rows to separate the national climate from the local one: with
municipality effects, and with municipality and year effects, each with the real
climate and with 300 shuffles.

### Randomness and repetition

- The seed of the models, the splits and the intervals is {seed}. The shuffles
  of the placebo and of the panel use the seeds 0, 1, 2 and so on.
- Each LightGBM uses one thread and its deterministic mode. The models are
  trained in parallel, which does not change the result.
- The intervals of 95% have 2,000 draws. They do not train again: they draw
  years and municipalities, or departments for location, among the predictions
  that were already made.
- The accuracy is computed with all the tested rows together, not as the mean of
  each year.
- `docs/results/predictions.parquet` has every prediction of the tests of
  climate, by crop, municipality, year, test and model.

## Terms

- **Yield:** production divided by harvested area, in tons per hectare (t/ha).
- **EVA:** municipal agricultural evaluations, the official yearly estimates of
  area and production.
- **Baseline:** a simple rule that a model has to beat.
- **95% confidence interval (CI):** the values that are compatible with the
  data. If it includes zero, the effect may not exist.
- **Quantile:** the value that leaves a given percentage of the cases below it.
- **Coverage:** percentage of the real yields that fell inside the range.
- **Pinball loss:** error of a range. It grows when the range is wrong and also
  when it is too wide, so a lower one is better.
- **Spearman correlation:** whether two lists have the same order. 1 is the same
  order and 0 is no relation.
- **Tercile:** each of three groups of the same size: low, medium and high.
- **ENSO:** the cycle of El Niño and La Niña, which the ONI measures.

## References

- Funk, C. and others (2015). The climate hazards infrared precipitation with
  stations: a new environmental record for monitoring extremes. *Scientific
  Data*, 2.
- Hoerl, A. E. and Kennard, R. W. (1970). Ridge regression: biased estimation
  for nonorthogonal problems. *Technometrics*, 12(1).
- Ke, G. and others (2017). LightGBM: a highly efficient gradient boosting
  decision tree. *Advances in Neural Information Processing Systems*, 30.
- Romano, Y., Patterson, E. and Candès, E. (2019). Conformalized quantile
  regression. *Advances in Neural Information Processing Systems*, 32.

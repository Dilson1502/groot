# How this research was done

This document tells the whole path from the public data to the results: where
each dataset comes from, how it was cleaned, what was decided and why, which
algorithms were used, how they were tested and what they cannot say. It is
written for the organizations that publish or use these data, and for anyone who
wants to check or continue the work.

The pipeline writes it, together with [RESULTS.md](RESULTS.md), so every result
comes from the delivered tables. The full tables are in `results/`, and the
short list of choices is in [DECISIONS.md](DECISIONS.md).

The organizations named here published the data. They did not take part in this
work and do not endorse its conclusions.

## Summary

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
- **The main limit is the data.** Many municipal yields repeat the previous year
  or change by the same factor in the whole country. Section 4 measures it.

## 1. Questions

A crop that takes years to produce is a long decision, and the public data that
could support it are spread over many portals. This work joins them and asks:

1. If the past yields of a municipality are known, does climate improve the
   prediction of a future year?
2. Do soils, suitability, prices, credit, technology or national production
   improve it?
3. If the past yields of a place are not known, do its neighbors or its location
   tell whether it is a good zone?
4. Can the next years be forecast, and how often is that forecast right?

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
| Coca area | Ministry of Justice | Hectares detected by municipality and year | `acs4-3wgp` |
| Coffee statistics | Coffee Federation (FNC) | Monthly national production, domestic price, and area by department and technology | [Page](https://federaciondecafeteros.org/wp/estadisticas-cafeteras/) |
| World prices | World Bank | Monthly prices of arabica coffee and cocoa | [Page](https://www.worldbank.org/en/research/commodity-markets) |
| POWER | NASA | Monthly climate at each municipal seat, in cells of about 50 km | [API](https://power.larc.nasa.gov/docs/services/api/) |
| CHIRPS v3 | Climate Hazards Center | Monthly rainfall, in cells of about 5 km | [Images](https://data.chc.ucsb.edu/products/CHIRPS/v3.0/) |
| ONI | NOAA | Index of El Niño and La Niña | [File](https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt) |
| SRTM | OpenTopoData | Elevation of each municipal seat | [API](https://www.opentopodata.org/) |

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
  NASA or the coordinates. It can go on without soils, coca, credit, world
  prices or CHIRPS, and the report names the missing ones.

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
a different weight. The totals were compared with those of the
Federation, in green coffee. Since 2013 the EVA give between {ratio_low_since}
and {ratio_high_since} times that figure, before and after the change of name. No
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
  change by the same factor (±1%): {adjusted_years}. That looks like a correction
  applied to everyone, not like the harvest of each place. The analysis is
  repeated without those years.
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
  median of its samples only when it has at least five. They are matched by name,
  without accents or capitals, because that source has no codes.
- **Coca:** a municipality without a record has zero hectares.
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
- **Data that change every year,** such as credit, coca, prices and technology,
  enter with the value of the year before.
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
model is stored: each run trains them again.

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
  before it. The tested years are {first_test_year}-{last_year}. This is the main
  test, because it is the real situation of someone who decides.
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

## 9. Choices made after seeing results

A test is only worth as much as the rules set before it. These changed later:

- **Zones of the page.** The first rule asked the neighbors to get both the order
  and the level of the yields right. Coffee gets the order and not the level.
  The page now only asks for the order. It says low, medium or high, and warns
  that the tons of the zone describe the past.
- **Forecast of the next year.** With the first method and rule, neither crop
  could be shown. Three methods were then compared, with a criterion written
  before training them. The owner decided to show the forecast with its real
  percentage of success next to it.
- **Choosing among three methods** with the same years makes the chosen one look
  slightly better than it is.
- **Several years ahead.** The method and the rule were stored in Git before the
  test. Only one detail was settled later: the next year of coffee, which does
  not meet the rule, does not stop the second one.

## 10. From the analysis to the app

The tables go to a Postgres database, an API reads them and a page shows them.
For a place, the page gives the history of its municipality, the limits of the
next years with their reliability, the class of the zone when the test supports
it, the suitability of UPRA, the rainfall and the warming. Up to four sites can
be compared in one chart. It does not recommend investing or promise a harvest.
The coordinates that someone writes are not logged, because they may point to
their land.

## 11. What each organization can take from this

- **UPRA and the Ministry of Agriculture.** The audit gives, by crop and year,
  the share of municipalities that repeat or adjust their yield, and the list of
  doubtful records. Publishing whether each figure was measured, estimated,
  copied or adjusted, and what changed in 2019, would make the EVA far more
  useful for predicting.
- **Coffee Federation.** Its monthly production is known before the EVA and can
  correct the national level of a year. Open yields by municipality, age and
  variety would allow the test that is missing here.
- **AGROSAVIA and FINAGRO.** Soils and credit did not show a provable improvement
  when they were aggregated by municipality. With results by plot, or more
  years of credit, the question can be asked again with the same code.
- **Local governments, associations and technical assistance.** The range of each
  municipality is a reference to compare a farm with, not a target. The width
  of the range is as important as its center.
- **Researchers.** The gap between the random split and the future years, the
  placebo and the baseline of repeating the last year are checks that any study
  with the EVA can copy.

## 12. Limits

- The yields are municipal estimates that someone reported. They are not
  measurements in plots, and the reasons for the repeated values are not
  documented.
- There are {n_years} years of yields and {n_test_years} for testing. The climate
  of a year is similar in much of the country, so there are fewer independent
  cases than rows.
- The climate and the elevation are those of the municipal seat. In the
  mountains, a farm may be much higher or lower.
- No open data by municipality and year were found about the age and variety of
  the plants, which matter a lot. Pests, renewal and fertilization were not
  studied either.
- A high yield says nothing about costs, quality, prices or profit.
- The past reliability of a range does not guarantee the future one, above all
  if the reporting system changes again.

## 13. How to repeat it

Only Docker is needed. `docker compose up --build` downloads the data, repeats
the analysis, writes the tables and this document, and opens the app. The
versions of the programs and the seed are fixed. A new year of the EVA is added
without changing the code. The usage is in [README.md](README.md).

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

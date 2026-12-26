# Coffee and cocoa yields in Colombia: results

1. **How much does climate add?** Nothing that can be proven when predicting future years. Change in R² when climate is added to the history of the municipality: coffee -0.022 (95% CI: -0.071 to 0.021) with ridge and -0.032 (95% CI: -0.126 to 0.046) with LightGBM; cocoa -0.007 (95% CI: -0.017 to 0.002) with ridge and -0.013 (95% CI: -0.045 to 0.018) with LightGBM.

2. **Which other data help?** Blocks that improve the prediction of future years with both models: in coffee, none; in cocoa, none. In coffee, correcting the previous year's value with the national production published by the Federation changes R² from 0.27 to 0.34: 0.080 (95% CI: 0.014 to 0.172). It corrects the level of the country in that year, it does not tell municipalities apart, and part of it may come from the EVA being adjusted to that figure. Added to the models, there is no provable improvement: ridge 0.000 (95% CI: -0.021 to 0.017); LightGBM 0.002 (95% CI: -0.097 to 0.087).

3. **Does location help to choose where to sow?** Test: decide with 2007-2018 from the ten neighboring municipalities and look at what happened in 2019-2025. In coffee, only as rough guidance: it ranks zones but misses the level. Rank correlation 0.36 (95% CI: 0.19 to 0.48), R² -0.09; the municipalities marked as high yielded 1.04 times the national mean and those marked as low, 0.89. In cocoa, the neighbors do not help to choose. Rank correlation 0.11 (95% CI: -0.02 to 0.21), R² -0.41; the municipalities marked as high yielded 1.03 times the national mean and those marked as low, 0.97. The best of the other models (ridge: coordinates and elevation) barely ranks: 0.18 (95% CI: 0.09 to 0.24), with 1.03 against 0.94. It is a weak signal, picked among several models, and is not enough to choose a site.

4. **Can the next years be forecast?** Only as a range. Test: predict each year with the earlier ones and give a range that should contain 80% of the yields. In coffee, it contained 80% of the yields, and 39% in the worst year (2017); the central value does not provably improve on repeating the previous year (change in R² -0.041 (95% CI: -0.174 to 0.158)). In cocoa, it contained 79% of the yields, and 47% in the worst year (2019); the central value does not provably improve on repeating the previous year (change in R² 0.045 (95% CI: -0.016 to 0.123)). The years ahead that can be shown, with the share of yields that their ranges contained: 2 in coffee (between 80% and 81%); 4 in cocoa (between 78% and 83%). Between two municipalities, choosing the one with the higher central value for the next year scores, where guessing gives 50 and always being right gives 100: 66 in coffee (it can be used to name a favorite); 60 in cocoa (it can be used to name a favorite).

R² measures how much of the yield differences is predicted: 1 is perfect and 0 is the same as always predicting the mean. 95% CI is the confidence interval. A contribution only counts as proven when its interval does not include zero.

## Data quality

The EVA (municipal agricultural evaluations) are the only municipal source of yields, and they have problems of origin that cannot be fixed. These limit what any model can learn: a copied value makes "repeat the previous year" look right.

- 19810 pairs of municipality and year with data for the previous year are used. 543 records were discarded: cocoa, no harvested area: 410; cocoa, no production: 25; coffee, department and year with yields multiplied by ~10: 13; coffee, no harvested area: 91; coffee, no production: 4.

- Coffee: the EVA total was between 1.09 and 1.51 times the Federation's in 2007-2012, and between 0.95 and 1.05 since 2013. Both series are in the same unit, green coffee, although the new one says "parchment".

Percentage of municipalities that repeat the previous year's yield, percentage that change by the same factor (±1%) and correlation with the previous year:

| Crop | Year | % repeats | % same factor | Median factor | Correlation | Uniform adjustment |
| --- | --- | --- | --- | --- | --- | --- |
| cocoa | 2008 | 28 | 30 | 1.00 | 0.65 |  |
| cocoa | 2009 | 36 | 35 | 1.00 | 0.61 |  |
| cocoa | 2010 | 35 | 34 | 1.00 | 0.65 |  |
| cocoa | 2011 | 40 | 39 | 1.00 | 0.70 |  |
| cocoa | 2012 | 37 | 38 | 1.00 | 0.64 |  |
| cocoa | 2013 | 42 | 43 | 1.00 | 0.67 |  |
| cocoa | 2014 | 53 | 54 | 1.00 | 0.83 |  |
| cocoa | 2015 | 51 | 50 | 1.00 | 0.75 |  |
| cocoa | 2016 | 48 | 48 | 1.00 | 0.77 |  |
| cocoa | 2017 | 55 | 55 | 1.00 | 0.84 |  |
| cocoa | 2018 | 68 | 68 | 1.00 | 0.92 |  |
| cocoa | 2019 | 18 | 18 | 1.00 | 0.03 |  |
| cocoa | 2020 | 42 | 43 | 1.00 | 0.46 |  |
| cocoa | 2021 | 34 | 34 | 1.00 | 0.37 |  |
| cocoa | 2022 | 50 | 50 | 1.00 | 0.68 |  |
| cocoa | 2023 | 70 | 70 | 1.00 | 0.79 |  |
| cocoa | 2024 | 86 | 86 | 1.00 | 0.73 |  |
| cocoa | 2025 | 70 | 70 | 1.00 | 0.81 |  |
| coffee | 2008 | 26 | 29 | 1.00 | 0.80 |  |
| coffee | 2009 | 17 | 9 | 0.96 | 0.75 |  |
| coffee | 2010 | 31 | 33 | 1.00 | 0.77 |  |
| coffee | 2011 | 22 | 5 | 0.93 | 0.69 |  |
| coffee | 2012 | 24 | 25 | 1.00 | 0.42 |  |
| coffee | 2013 | 3 | 5 | 0.93 | 0.42 |  |
| coffee | 2014 | 0 | 89 | 1.08 | 0.99 | yes |
| coffee | 2015 | 1 | 5 | 1.27 | 0.44 |  |
| coffee | 2016 | 2 | 93 | 1.03 | 0.99 | yes |
| coffee | 2017 | 2 | 4 | 0.98 | 0.33 |  |
| coffee | 2018 | 2 | 83 | 1.02 | 1.00 | yes |
| coffee | 2019 | 1 | 3 | 1.16 | 0.18 |  |
| coffee | 2020 | 4 | 55 | 0.92 | 0.41 | yes |
| coffee | 2021 | 0 | 18 | 0.91 | 0.28 |  |
| coffee | 2022 | 3 | 7 | 0.87 | 0.53 |  |
| coffee | 2023 | 5 | 5 | 0.98 | 0.59 |  |
| coffee | 2024 | 3 | 71 | 1.24 | 0.78 | yes |
| coffee | 2025 | 58 | 61 | 1.00 | 0.91 |  |

## 1. Climate

Models that predict future years (test 2013-2025, trained only on earlier years):

| Crop | Model | n | R² | RMSE | MAE |
| --- | --- | --- | --- | --- | --- |
| coffee | baseline: previous year | 7913 | 0.28 | 0.266 | 0.175 |
| coffee | baseline: historical mean | 7913 | -0.08 | 0.326 | 0.249 |
| coffee | ridge: history | 7913 | 0.33 | 0.256 | 0.189 |
| coffee | ridge: history+climate | 7913 | 0.31 | 0.260 | 0.193 |
| coffee | lgbm: history | 7913 | 0.31 | 0.262 | 0.192 |
| coffee | lgbm: history+climate+ENSO | 7913 | 0.27 | 0.267 | 0.190 |
| coffee | lgbm: climate only | 7913 | -0.06 | 0.324 | 0.244 |
| coffee | FE panel + climate | 7913 | -0.01 | 0.315 | 0.238 |
| cocoa | baseline: previous year | 6880 | 0.36 | 0.151 | 0.073 |
| cocoa | baseline: historical mean | 6880 | 0.08 | 0.181 | 0.129 |
| cocoa | ridge: history | 6880 | 0.45 | 0.141 | 0.089 |
| cocoa | ridge: history+climate | 6880 | 0.44 | 0.142 | 0.091 |
| cocoa | lgbm: history | 6880 | 0.42 | 0.145 | 0.091 |
| cocoa | lgbm: history+climate+ENSO | 6880 | 0.40 | 0.146 | 0.093 |
| cocoa | lgbm: climate only | 6880 | 0.04 | 0.186 | 0.135 |
| cocoa | FE panel + climate | 6880 | 0.07 | 0.182 | 0.130 |

What climate adds in each form of validation:

| Crop | Validation | Years | Model with climate | R² without | R² with | Change | Reading |
| --- | --- | --- | --- | --- | --- | --- | --- |
| coffee | future years | all | ridge: history+climate | 0.33 | 0.31 | -0.022 (95% CI: -0.071 to 0.021) | not distinguishable from zero |
| coffee | future years | all | lgbm: history+climate+ENSO | 0.31 | 0.27 | -0.032 (95% CI: -0.126 to 0.046) | not distinguishable from zero |
| coffee | future years | without 2019 | ridge: history+climate | 0.35 | 0.33 | -0.021 (95% CI: -0.073 to 0.028) | not distinguishable from zero |
| coffee | future years | without 2019 | lgbm: history+climate+ENSO | 0.35 | 0.31 | -0.036 (95% CI: -0.135 to 0.042) | not distinguishable from zero |
| coffee | future years | 2013-2018 | ridge: history+climate | 0.44 | 0.43 | -0.006 (95% CI: -0.022 to 0.028) | not distinguishable from zero |
| coffee | future years | 2013-2018 | lgbm: history+climate+ENSO | 0.42 | 0.28 | -0.138 (95% CI: -0.267 to 0.010) | not distinguishable from zero |
| coffee | future years | 2019-2025 | ridge: history+climate | 0.25 | 0.22 | -0.032 (95% CI: -0.119 to 0.036) | not distinguishable from zero |
| coffee | future years | 2019-2025 | lgbm: history+climate+ENSO | 0.22 | 0.25 | 0.029 (95% CI: -0.041 to 0.083) | not distinguishable from zero |
| coffee | future years | without uniform-adjustment years | ridge: history+climate | 0.25 | 0.23 | -0.025 (95% CI: -0.048 to -0.002) | worsens |
| coffee | future years | without uniform-adjustment years | lgbm: history+climate+ENSO | 0.24 | 0.23 | -0.012 (95% CI: -0.094 to 0.050) | not distinguishable from zero |
| coffee | unseen municipality, with its own history | all | ridge: history+climate | 0.47 | 0.50 | 0.026 (95% CI: 0.003 to 0.055) | improves |
| coffee | unseen municipality, with its own history | all | lgbm: history+climate+ENSO | 0.59 | 0.62 | 0.034 (95% CI: 0.021 to 0.052) | improves |
| coffee | unseen municipality, without history | all | ridge: location+climate | 0.05 | 0.14 | 0.094 (95% CI: 0.051 to 0.142) | improves |
| coffee | unseen municipality, without history | all | lgbm: location+climate+ENSO | 0.09 | 0.35 | 0.252 (95% CI: 0.192 to 0.328) | improves |
| coffee | unseen department, with its own history | all | ridge: history+climate | 0.46 | 0.48 | 0.021 (95% CI: -0.002 to 0.048) | not distinguishable from zero |
| coffee | unseen department, with its own history | all | lgbm: history+climate+ENSO | 0.56 | 0.57 | 0.004 (95% CI: -0.009 to 0.018) | not distinguishable from zero |
| coffee | unseen department, without history | all | ridge: location+climate | 0.00 | 0.07 | 0.075 (95% CI: 0.029 to 0.125) | improves |
| coffee | unseen department, without history | all | lgbm: location+climate+ENSO | -0.01 | 0.16 | 0.169 (95% CI: 0.110 to 0.246) | improves |
| coffee | future years | without 2019 (retrained) | ridge: history+climate | 0.37 | 0.36 | -0.013 (95% CI: -0.086 to 0.050) | not distinguishable from zero |
| coffee | future years | without 2019 (retrained) | lgbm: history+climate+ENSO | 0.36 | 0.32 | -0.042 (95% CI: -0.144 to 0.044) | not distinguishable from zero |
| coffee | future years | without uniform-adjustment years (retrained) | ridge: history+climate | 0.15 | 0.05 | -0.099 (95% CI: -0.289 to -0.020) | worsens |
| coffee | future years | without uniform-adjustment years (retrained) | lgbm: history+climate+ENSO | 0.23 | 0.15 | -0.077 (95% CI: -0.200 to 0.102) | not distinguishable from zero |
| cocoa | future years | all | ridge: history+climate | 0.45 | 0.44 | -0.007 (95% CI: -0.017 to 0.002) | not distinguishable from zero |
| cocoa | future years | all | lgbm: history+climate+ENSO | 0.42 | 0.40 | -0.013 (95% CI: -0.045 to 0.018) | not distinguishable from zero |
| cocoa | future years | without 2019 | ridge: history+climate | 0.51 | 0.51 | -0.008 (95% CI: -0.018 to 0.001) | not distinguishable from zero |
| cocoa | future years | without 2019 | lgbm: history+climate+ENSO | 0.49 | 0.47 | -0.019 (95% CI: -0.051 to 0.012) | not distinguishable from zero |
| cocoa | future years | 2013-2018 | ridge: history+climate | 0.59 | 0.59 | -0.002 (95% CI: -0.014 to 0.012) | not distinguishable from zero |
| cocoa | future years | 2013-2018 | lgbm: history+climate+ENSO | 0.57 | 0.56 | -0.009 (95% CI: -0.033 to 0.024) | not distinguishable from zero |
| cocoa | future years | 2019-2025 | ridge: history+climate | 0.34 | 0.33 | -0.011 (95% CI: -0.025 to 0.000) | worsens |
| cocoa | future years | 2019-2025 | lgbm: history+climate+ENSO | 0.30 | 0.29 | -0.016 (95% CI: -0.065 to 0.033) | not distinguishable from zero |
| cocoa | unseen municipality, with its own history | all | ridge: history+climate | 0.46 | 0.46 | 0.002 (95% CI: -0.004 to 0.008) | not distinguishable from zero |
| cocoa | unseen municipality, with its own history | all | lgbm: history+climate+ENSO | 0.45 | 0.49 | 0.039 (95% CI: 0.014 to 0.081) | improves |
| cocoa | unseen municipality, without history | all | ridge: location+climate | 0.03 | 0.03 | 0.004 (95% CI: -0.005 to 0.014) | not distinguishable from zero |
| cocoa | unseen municipality, without history | all | lgbm: location+climate+ENSO | 0.01 | 0.10 | 0.086 (95% CI: 0.055 to 0.122) | improves |
| cocoa | unseen department, with its own history | all | ridge: history+climate | 0.46 | 0.46 | 0.000 (95% CI: -0.005 to 0.006) | not distinguishable from zero |
| cocoa | unseen department, with its own history | all | lgbm: history+climate+ENSO | 0.44 | 0.46 | 0.027 (95% CI: 0.005 to 0.059) | improves |
| cocoa | unseen department, without history | all | ridge: location+climate | 0.02 | 0.01 | -0.005 (95% CI: -0.014 to 0.006) | not distinguishable from zero |
| cocoa | unseen department, without history | all | lgbm: location+climate+ENSO | -0.02 | 0.00 | 0.024 (95% CI: -0.001 to 0.050) | not distinguishable from zero |
| cocoa | future years | without 2019 (retrained) | ridge: history+climate | 0.52 | 0.52 | -0.004 (95% CI: -0.014 to 0.004) | not distinguishable from zero |
| cocoa | future years | without 2019 (retrained) | lgbm: history+climate+ENSO | 0.49 | 0.49 | -0.001 (95% CI: -0.018 to 0.019) | not distinguishable from zero |

For unseen municipalities, the model does know other municipalities in the same year. Climate can then help it to recognize whether the year was good or bad for the country, which is unknown when predicting a future year.

**Placebo.** Same model with the climate of other years: coffee, R² 0.275 with the real climate and a median of 0.287 (0.232 to 0.362) with shuffled years; the real one beats 12 of 30; cocoa, R² 0.402 with the real climate and a median of 0.414 (0.386 to 0.440) with shuffled years; the real one beats 7 of 30.

**Panel: national or local signal.** Share of the in-sample variation that climate explains. With a year effect, only the difference between municipalities in the same year remains. Without beating the shuffled years, there is no signal:

| Crop | Fixed effects | Within R² | Shuffled, median | Shuffled, 95th percentile | p |
| --- | --- | --- | --- | --- | --- |
| coffee | municipality | 0.100 | 0.047 | 0.092 | 0.037 |
| coffee | municipality + year | 0.003 | 0.005 | 0.009 | 0.857 |
| cocoa | municipality | 0.010 | 0.008 | 0.015 | 0.262 |
| cocoa | municipality + year | 0.002 | 0.003 | 0.006 | 0.814 |

**Other hyperparameters.** What climate adds in future years:

| Crop | Model | Variant | R² without | R² with | Change |
| --- | --- | --- | --- | --- | --- |
| coffee | ridge: history+climate | less regularized | 0.33 | 0.31 | -0.023 (95% CI: -0.071 to 0.020) |
| coffee | lgbm: history+climate+ENSO | simpler | 0.30 | 0.29 | -0.009 (95% CI: -0.076 to 0.058) |
| coffee | ridge: history+climate | more regularized | 0.33 | 0.32 | -0.011 (95% CI: -0.061 to 0.031) |
| coffee | lgbm: history+climate+ENSO | more complex | 0.31 | 0.26 | -0.052 (95% CI: -0.172 to 0.038) |
| cocoa | ridge: history+climate | less regularized | 0.45 | 0.44 | -0.008 (95% CI: -0.018 to 0.001) |
| cocoa | lgbm: history+climate+ENSO | simpler | 0.42 | 0.41 | -0.014 (95% CI: -0.045 to 0.013) |
| cocoa | ridge: history+climate | more regularized | 0.44 | 0.44 | -0.004 (95% CI: -0.011 to 0.003) |
| cocoa | lgbm: history+climate+ENSO | more complex | 0.39 | 0.38 | -0.009 (95% CI: -0.039 to 0.022) |

**How misleading the random split is.** R² of LightGBM with climate only when rows are mixed at random, against future years: coffee, 0.36 against -0.06; cocoa, 0.16 against 0.04.

## 2. Other open data

Change in R² in future years when each block is added, on its own, to the history. There are 34 comparisons: by chance, some may differ from zero.

| Crop | Block | Model | Change | Reading |
| --- | --- | --- | --- | --- |
| cocoa | Agrosavia soils | lgbm | 0.005 (95% CI: -0.004 to 0.014) | not distinguishable from zero |
| cocoa | Agrosavia soils | ridge | -0.002 (95% CI: -0.006 to 0.002) | not distinguishable from zero |
| cocoa | CHIRPS rainfall | lgbm | 0.001 (95% CI: -0.012 to 0.012) | not distinguishable from zero |
| cocoa | CHIRPS rainfall | ridge | 0.002 (95% CI: -0.004 to 0.008) | not distinguishable from zero |
| cocoa | ENSO (ONI) | lgbm | -0.009 (95% CI: -0.039 to 0.020) | not distinguishable from zero |
| cocoa | ENSO (ONI) | ridge | 0.005 (95% CI: -0.004 to 0.016) | not distinguishable from zero |
| cocoa | FINAGRO credit | lgbm | 0.001 (95% CI: -0.005 to 0.007) | not distinguishable from zero |
| cocoa | FINAGRO credit | ridge | -0.004 (95% CI: -0.020 to 0.000) | not distinguishable from zero |
| cocoa | UPRA suitability | lgbm | 0.003 (95% CI: -0.004 to 0.010) | not distinguishable from zero |
| cocoa | UPRA suitability | ridge | 0.001 (95% CI: -0.003 to 0.004) | not distinguishable from zero |
| cocoa | coca | lgbm | 0.000 (95% CI: -0.004 to 0.005) | not distinguishable from zero |
| cocoa | coca | ridge | -0.001 (95% CI: -0.002 to 0.000) | not distinguishable from zero |
| cocoa | mean climate of the site | lgbm | 0.001 (95% CI: -0.005 to 0.007) | not distinguishable from zero |
| cocoa | mean climate of the site | ridge | 0.000 (95% CI: -0.002 to 0.002) | not distinguishable from zero |
| cocoa | prices | lgbm | -0.004 (95% CI: -0.026 to 0.016) | not distinguishable from zero |
| cocoa | prices | ridge | -0.008 (95% CI: -0.026 to 0.004) | not distinguishable from zero |
| coffee | Agrosavia soils | lgbm | 0.002 (95% CI: -0.010 to 0.014) | not distinguishable from zero |
| coffee | Agrosavia soils | ridge | 0.000 (95% CI: -0.003 to 0.003) | not distinguishable from zero |
| coffee | CHIRPS rainfall | lgbm | -0.016 (95% CI: -0.048 to 0.011) | not distinguishable from zero |
| coffee | CHIRPS rainfall | ridge | 0.005 (95% CI: -0.022 to 0.031) | not distinguishable from zero |
| coffee | ENSO (ONI) | lgbm | -0.024 (95% CI: -0.135 to 0.065) | not distinguishable from zero |
| coffee | ENSO (ONI) | ridge | 0.014 (95% CI: -0.055 to 0.091) | not distinguishable from zero |
| coffee | FINAGRO credit | lgbm | 0.003 (95% CI: -0.005 to 0.011) | not distinguishable from zero |
| coffee | FINAGRO credit | ridge | -0.013 (95% CI: -0.079 to 0.002) | not distinguishable from zero |
| coffee | UPRA suitability | lgbm | -0.001 (95% CI: -0.008 to 0.005) | not distinguishable from zero |
| coffee | UPRA suitability | ridge | 0.000 (95% CI: -0.003 to 0.003) | not distinguishable from zero |
| coffee | coca | lgbm | -0.001 (95% CI: -0.013 to 0.007) | not distinguishable from zero |
| coffee | coca | ridge | 0.000 (95% CI: -0.002 to 0.001) | not distinguishable from zero |
| coffee | coffee plantation technology | lgbm | 0.002 (95% CI: -0.015 to 0.016) | not distinguishable from zero |
| coffee | coffee plantation technology | ridge | 0.011 (95% CI: -0.028 to 0.054) | not distinguishable from zero |
| coffee | mean climate of the site | lgbm | 0.000 (95% CI: -0.012 to 0.010) | not distinguishable from zero |
| coffee | mean climate of the site | ridge | 0.001 (95% CI: -0.007 to 0.009) | not distinguishable from zero |
| coffee | prices | lgbm | -0.023 (95% CI: -0.095 to 0.032) | not distinguishable from zero |
| coffee | prices | ridge | -0.027 (95% CI: -0.110 to 0.054) | not distinguishable from zero |

**National coffee production.** It only uses the Federation's production of the year and the totals of the previous one, which are known before the EVA are published. It is evaluated since 2014, the first year in which both sources agreed on the previous one. `rule` is repeating the previous year's yield.

| Years | Model | Block | R² without | R² with | Change | Reading |
| --- | --- | --- | --- | --- | --- | --- |
| without 2019 | rule | + full-year Federation production | 0.35 | 0.43 | 0.087 (95% CI: 0.021 to 0.181) | improves |
| without 2019 | rule | + January-September Federation production | 0.35 | 0.42 | 0.067 (95% CI: -0.011 to 0.168) | not distinguishable from zero |
| 2014-2018 | rule | + full-year Federation production | 0.50 | 0.56 | 0.058 (95% CI: -0.026 to 0.339) | not distinguishable from zero |
| 2014-2018 | rule | + January-September Federation production | 0.50 | 0.54 | 0.045 (95% CI: -0.028 to 0.306) | not distinguishable from zero |
| 2019-2025 | rule | + full-year Federation production | 0.15 | 0.24 | 0.091 (95% CI: 0.016 to 0.184) | improves |
| 2019-2025 | rule | + January-September Federation production | 0.15 | 0.22 | 0.071 (95% CI: -0.030 to 0.178) | not distinguishable from zero |
| without uniform-adjustment years | rule | + full-year Federation production | 0.06 | 0.13 | 0.070 (95% CI: -0.002 to 0.213) | not distinguishable from zero |
| without uniform-adjustment years | rule | + January-September Federation production | 0.06 | 0.10 | 0.040 (95% CI: -0.041 to 0.185) | not distinguishable from zero |
| all 2014-2025 | rule | + full-year Federation production | 0.27 | 0.34 | 0.080 (95% CI: 0.014 to 0.172) | improves |
| all 2014-2025 | rule | + January-September Federation production | 0.27 | 0.33 | 0.062 (95% CI: -0.014 to 0.159) | not distinguishable from zero |
| without 2019 | ridge | + full-year Federation production | 0.32 | 0.32 | 0.000 (95% CI: -0.023 to 0.018) | not distinguishable from zero |
| without 2019 | ridge | + January-September Federation production | 0.32 | 0.32 | -0.002 (95% CI: -0.026 to 0.014) | not distinguishable from zero |
| without 2019 | ridge | + climate | 0.32 | 0.30 | -0.022 (95% CI: -0.081 to 0.031) | not distinguishable from zero |
| without 2019 | ridge | + full-year Federation production and climate | 0.32 | 0.29 | -0.036 (95% CI: -0.120 to 0.030) | not distinguishable from zero |
| 2014-2018 | ridge | + full-year Federation production | 0.38 | 0.36 | -0.022 (95% CI: -0.081 to 0.001) | not distinguishable from zero |
| 2014-2018 | ridge | + January-September Federation production | 0.38 | 0.37 | -0.016 (95% CI: -0.061 to 0.005) | not distinguishable from zero |
| 2014-2018 | ridge | + climate | 0.38 | 0.38 | -0.004 (95% CI: -0.025 to 0.043) | not distinguishable from zero |
| 2014-2018 | ridge | + full-year Federation production and climate | 0.38 | 0.39 | 0.004 (95% CI: -0.033 to 0.097) | not distinguishable from zero |
| 2019-2025 | ridge | + full-year Federation production | 0.25 | 0.27 | 0.011 (95% CI: -0.015 to 0.030) | not distinguishable from zero |
| 2019-2025 | ridge | + January-September Federation production | 0.25 | 0.26 | 0.005 (95% CI: -0.020 to 0.023) | not distinguishable from zero |
| 2019-2025 | ridge | + climate | 0.25 | 0.22 | -0.032 (95% CI: -0.119 to 0.036) | not distinguishable from zero |
| 2019-2025 | ridge | + full-year Federation production and climate | 0.25 | 0.20 | -0.051 (95% CI: -0.174 to 0.031) | not distinguishable from zero |
| without uniform-adjustment years | ridge | + full-year Federation production | 0.18 | 0.18 | 0.002 (95% CI: -0.021 to 0.012) | not distinguishable from zero |
| without uniform-adjustment years | ridge | + January-September Federation production | 0.18 | 0.18 | 0.001 (95% CI: -0.027 to 0.017) | not distinguishable from zero |
| without uniform-adjustment years | ridge | + climate | 0.18 | 0.15 | -0.027 (95% CI: -0.052 to 0.002) | not distinguishable from zero |
| without uniform-adjustment years | ridge | + full-year Federation production and climate | 0.18 | 0.15 | -0.026 (95% CI: -0.070 to 0.024) | not distinguishable from zero |
| all 2014-2025 | ridge | + full-year Federation production | 0.30 | 0.30 | 0.000 (95% CI: -0.021 to 0.017) | not distinguishable from zero |
| all 2014-2025 | ridge | + January-September Federation production | 0.30 | 0.30 | -0.001 (95% CI: -0.022 to 0.013) | not distinguishable from zero |
| all 2014-2025 | ridge | + climate | 0.30 | 0.28 | -0.023 (95% CI: -0.077 to 0.024) | not distinguishable from zero |
| all 2014-2025 | ridge | + full-year Federation production and climate | 0.30 | 0.26 | -0.033 (95% CI: -0.111 to 0.026) | not distinguishable from zero |
| without 2019 | lgbm | + full-year Federation production | 0.32 | 0.32 | -0.001 (95% CI: -0.104 to 0.087) | not distinguishable from zero |
| without 2019 | lgbm | + January-September Federation production | 0.32 | 0.34 | 0.016 (95% CI: -0.110 to 0.114) | not distinguishable from zero |
| without 2019 | lgbm | + climate | 0.32 | 0.30 | -0.022 (95% CI: -0.074 to 0.029) | not distinguishable from zero |
| without 2019 | lgbm | + full-year Federation production and climate | 0.32 | 0.33 | 0.005 (95% CI: -0.068 to 0.077) | not distinguishable from zero |
| 2014-2018 | lgbm | + full-year Federation production | 0.37 | 0.26 | -0.116 (95% CI: -0.264 to 0.104) | not distinguishable from zero |
| 2014-2018 | lgbm | + January-September Federation production | 0.37 | 0.25 | -0.121 (95% CI: -0.365 to 0.086) | not distinguishable from zero |
| 2014-2018 | lgbm | + climate | 0.37 | 0.32 | -0.053 (95% CI: -0.142 to 0.053) | not distinguishable from zero |
| 2014-2018 | lgbm | + full-year Federation production and climate | 0.37 | 0.35 | -0.016 (95% CI: -0.130 to 0.164) | not distinguishable from zero |
| 2019-2025 | lgbm | + full-year Federation production | 0.22 | 0.28 | 0.057 (95% CI: -0.017 to 0.116) | not distinguishable from zero |
| 2019-2025 | lgbm | + January-September Federation production | 0.22 | 0.31 | 0.090 (95% CI: 0.028 to 0.150) | improves |
| 2019-2025 | lgbm | + climate | 0.22 | 0.22 | 0.001 (95% CI: -0.050 to 0.056) | not distinguishable from zero |
| 2019-2025 | lgbm | + full-year Federation production and climate | 0.22 | 0.24 | 0.022 (95% CI: -0.060 to 0.094) | not distinguishable from zero |
| without uniform-adjustment years | lgbm | + full-year Federation production | 0.17 | 0.19 | 0.016 (95% CI: -0.079 to 0.114) | not distinguishable from zero |
| without uniform-adjustment years | lgbm | + January-September Federation production | 0.17 | 0.22 | 0.047 (95% CI: 0.002 to 0.100) | improves |
| without uniform-adjustment years | lgbm | + climate | 0.17 | 0.19 | 0.014 (95% CI: -0.035 to 0.074) | not distinguishable from zero |
| without uniform-adjustment years | lgbm | + full-year Federation production and climate | 0.17 | 0.21 | 0.032 (95% CI: -0.044 to 0.120) | not distinguishable from zero |
| all 2014-2025 | lgbm | + full-year Federation production | 0.27 | 0.27 | 0.002 (95% CI: -0.097 to 0.087) | not distinguishable from zero |
| all 2014-2025 | lgbm | + January-September Federation production | 0.27 | 0.29 | 0.022 (95% CI: -0.099 to 0.118) | not distinguishable from zero |
| all 2014-2025 | lgbm | + climate | 0.27 | 0.26 | -0.016 (95% CI: -0.071 to 0.034) | not distinguishable from zero |
| all 2014-2025 | lgbm | + full-year Federation production and climate | 0.27 | 0.28 | 0.010 (95% CI: -0.058 to 0.080) | not distinguishable from zero |

Since 2013 the EVA total matches the Federation's almost exactly. Part of this improvement may reflect that the EVA are adjusted to that figure, and not a prediction of the harvest of each municipality.

## 3. Location

Yield relative to the national mean of each year, averaged by municipality. "old" is 2007-2018 and "new", 2019-2025. The test that resembles choosing where to sow is old → new. The tercile columns give the real relative yield of the municipalities that the model placed in the lowest and in the highest third.

| Crop | Trained on → evaluated on | Validation | Model | R² | Spearman | Low tercile | High tercile |
| --- | --- | --- | --- | --- | --- | --- | --- |
| coffee | all → all | held-out municipality | baseline: national mean | 0.00 |  |  |  |
| coffee | all → all | held-out municipality | neighbors (10 nearest) | 0.45 | 0.67 (95% CI: 0.52 to 0.78) | 0.80 | 1.05 |
| coffee | all → all | held-out municipality | ridge: coordinates and elevation | 0.19 | 0.45 (95% CI: 0.26 to 0.64) | 0.82 | 1.00 |
| coffee | all → all | held-out municipality | lgbm: coordinates and elevation | 0.41 | 0.64 (95% CI: 0.48 to 0.76) | 0.80 | 1.04 |
| coffee | all → all | held-out municipality | lgbm: coordinates, elevation, suitability and mean climate | 0.41 | 0.64 (95% CI: 0.48 to 0.76) | 0.81 | 1.04 |
| coffee | all → all | held-out department | baseline: national mean | -0.06 |  |  |  |
| coffee | all → all | held-out department | neighbors (10 nearest) | 0.04 | 0.39 (95% CI: 0.17 to 0.57) | 0.84 | 0.99 |
| coffee | all → all | held-out department | ridge: coordinates and elevation | 0.02 | 0.36 (95% CI: 0.18 to 0.57) | 0.83 | 0.99 |
| coffee | all → all | held-out department | lgbm: coordinates and elevation | 0.17 | 0.44 (95% CI: 0.24 to 0.62) | 0.83 | 0.99 |
| coffee | all → all | held-out department | lgbm: coordinates, elevation, suitability and mean climate | 0.17 | 0.47 (95% CI: 0.27 to 0.64) | 0.83 | 1.01 |
| coffee | new → new | held-out municipality | baseline: national mean | 0.00 |  |  |  |
| coffee | new → new | held-out municipality | neighbors (10 nearest) | 0.11 | 0.37 (95% CI: 0.18 to 0.48) | 0.87 | 1.03 |
| coffee | new → new | held-out municipality | ridge: coordinates and elevation | 0.06 | 0.25 (95% CI: 0.06 to 0.42) | 0.88 | 1.00 |
| coffee | new → new | held-out municipality | lgbm: coordinates and elevation | 0.11 | 0.35 (95% CI: 0.17 to 0.47) | 0.87 | 1.04 |
| coffee | new → new | held-out municipality | lgbm: coordinates, elevation, suitability and mean climate | 0.10 | 0.36 (95% CI: 0.19 to 0.48) | 0.87 | 1.03 |
| coffee | new → new | held-out department | baseline: national mean | -0.04 |  |  |  |
| coffee | new → new | held-out department | neighbors (10 nearest) | -0.11 | 0.14 (95% CI: -0.05 to 0.31) | 0.91 | 0.99 |
| coffee | new → new | held-out department | ridge: coordinates and elevation | -0.06 | 0.10 (95% CI: -0.07 to 0.27) | 0.91 | 0.97 |
| coffee | new → new | held-out department | lgbm: coordinates and elevation | -0.05 | 0.17 (95% CI: 0.00 to 0.32) | 0.90 | 0.98 |
| coffee | new → new | held-out department | lgbm: coordinates, elevation, suitability and mean climate | -0.04 | 0.20 (95% CI: 0.04 to 0.34) | 0.89 | 0.99 |
| coffee | old → new | held-out municipality | baseline: national mean | -0.04 |  |  |  |
| coffee | old → new | held-out municipality | neighbors (10 nearest) | -0.09 | 0.36 (95% CI: 0.19 to 0.48) | 0.89 | 1.04 |
| coffee | old → new | held-out municipality | ridge: coordinates and elevation | -0.03 | 0.27 (95% CI: 0.12 to 0.45) | 0.87 | 1.01 |
| coffee | old → new | held-out municipality | lgbm: coordinates and elevation | -0.05 | 0.33 (95% CI: 0.15 to 0.45) | 0.88 | 1.01 |
| coffee | old → new | held-out municipality | lgbm: coordinates, elevation, suitability and mean climate | -0.10 | 0.33 (95% CI: 0.15 to 0.45) | 0.88 | 1.02 |
| coffee | old → new | held-out department | baseline: national mean | -0.07 |  |  |  |
| coffee | old → new | held-out department | neighbors (10 nearest) | -0.22 | 0.23 (95% CI: 0.02 to 0.39) | 0.90 | 1.01 |
| coffee | old → new | held-out department | ridge: coordinates and elevation | -0.16 | 0.19 (95% CI: 0.05 to 0.37) | 0.87 | 0.97 |
| coffee | old → new | held-out department | lgbm: coordinates and elevation | -0.09 | 0.25 (95% CI: 0.05 to 0.39) | 0.90 | 1.00 |
| coffee | old → new | held-out department | lgbm: coordinates, elevation, suitability and mean climate | -0.06 | 0.29 (95% CI: 0.09 to 0.42) | 0.89 | 1.02 |
| coffee | old → new | known municipality | the municipality itself, earlier | -0.25 | 0.38 (95% CI: 0.23 to 0.48) | 0.86 | 1.03 |
| cocoa | all → all | held-out municipality | baseline: national mean | 0.00 |  |  |  |
| cocoa | all → all | held-out municipality | neighbors (10 nearest) | 0.15 | 0.39 (95% CI: 0.21 to 0.53) | 0.93 | 1.11 |
| cocoa | all → all | held-out municipality | ridge: coordinates and elevation | 0.07 | 0.28 (95% CI: 0.12 to 0.43) | 0.96 | 1.09 |
| cocoa | all → all | held-out municipality | lgbm: coordinates and elevation | 0.16 | 0.38 (95% CI: 0.22 to 0.52) | 0.94 | 1.11 |
| cocoa | all → all | held-out municipality | lgbm: coordinates, elevation, suitability and mean climate | 0.18 | 0.43 (95% CI: 0.28 to 0.57) | 0.93 | 1.13 |
| cocoa | all → all | held-out department | baseline: national mean | -0.02 |  |  |  |
| cocoa | all → all | held-out department | neighbors (10 nearest) | -0.03 | 0.21 (95% CI: 0.09 to 0.33) | 0.97 | 1.07 |
| cocoa | all → all | held-out department | ridge: coordinates and elevation | 0.02 | 0.22 (95% CI: 0.07 to 0.37) | 0.99 | 1.07 |
| cocoa | all → all | held-out department | lgbm: coordinates and elevation | 0.02 | 0.24 (95% CI: 0.13 to 0.38) | 0.97 | 1.08 |
| cocoa | all → all | held-out department | lgbm: coordinates, elevation, suitability and mean climate | 0.11 | 0.36 (95% CI: 0.23 to 0.49) | 0.94 | 1.11 |
| cocoa | new → new | held-out municipality | baseline: national mean | 0.00 |  |  |  |
| cocoa | new → new | held-out municipality | neighbors (10 nearest) | -0.01 | 0.16 (95% CI: 0.05 to 0.26) | 0.95 | 1.04 |
| cocoa | new → new | held-out municipality | ridge: coordinates and elevation | 0.01 | 0.14 (95% CI: 0.04 to 0.21) | 0.95 | 1.02 |
| cocoa | new → new | held-out municipality | lgbm: coordinates and elevation | -0.04 | 0.12 (95% CI: 0.00 to 0.24) | 0.95 | 1.01 |
| cocoa | new → new | held-out municipality | lgbm: coordinates, elevation, suitability and mean climate | -0.06 | 0.13 (95% CI: 0.01 to 0.24) | 0.96 | 1.04 |
| cocoa | new → new | held-out department | baseline: national mean | -0.01 |  |  |  |
| cocoa | new → new | held-out department | neighbors (10 nearest) | -0.04 | 0.10 (95% CI: 0.02 to 0.19) | 0.97 | 1.02 |
| cocoa | new → new | held-out department | ridge: coordinates and elevation | 0.01 | 0.11 (95% CI: 0.00 to 0.19) | 0.96 | 1.02 |
| cocoa | new → new | held-out department | lgbm: coordinates and elevation | -0.10 | 0.08 (95% CI: -0.02 to 0.18) | 0.98 | 1.00 |
| cocoa | new → new | held-out department | lgbm: coordinates, elevation, suitability and mean climate | -0.04 | 0.17 (95% CI: 0.08 to 0.25) | 0.95 | 1.04 |
| cocoa | old → new | held-out municipality | baseline: national mean | -0.11 |  |  |  |
| cocoa | old → new | held-out municipality | neighbors (10 nearest) | -0.41 | 0.11 (95% CI: -0.02 to 0.21) | 0.97 | 1.03 |
| cocoa | old → new | held-out municipality | ridge: coordinates and elevation | -0.11 | 0.18 (95% CI: 0.09 to 0.24) | 0.94 | 1.03 |
| cocoa | old → new | held-out municipality | lgbm: coordinates and elevation | -0.28 | 0.14 (95% CI: 0.02 to 0.25) | 0.95 | 1.03 |
| cocoa | old → new | held-out municipality | lgbm: coordinates, elevation, suitability and mean climate | -0.32 | 0.17 (95% CI: 0.04 to 0.27) | 0.94 | 1.04 |
| cocoa | old → new | held-out department | baseline: national mean | -0.11 |  |  |  |
| cocoa | old → new | held-out department | neighbors (10 nearest) | -0.43 | 0.05 (95% CI: -0.05 to 0.16) | 0.97 | 1.02 |
| cocoa | old → new | held-out department | ridge: coordinates and elevation | -0.14 | 0.17 (95% CI: 0.09 to 0.23) | 0.94 | 1.03 |
| cocoa | old → new | held-out department | lgbm: coordinates and elevation | -0.27 | 0.13 (95% CI: 0.01 to 0.24) | 0.96 | 1.03 |
| cocoa | old → new | held-out department | lgbm: coordinates, elevation, suitability and mean climate | -0.20 | 0.20 (95% CI: 0.10 to 0.28) | 0.94 | 1.04 |
| cocoa | old → new | known municipality | the municipality itself, earlier | -1.24 | 0.16 (95% CI: 0.06 to 0.26) | 0.95 | 1.05 |

Of the municipalities marked as high by the neighbors, old → new, these ended in the high tercile: 55% in coffee and 41% in cocoa; by chance it would be 33%.

The app shows a zone class only when the Spearman interval of that test is above zero. The original rule also required an R² above zero and was changed after seeing the results; the reason is in DECISIONS.md.

## 4. Forecast of the next years

LightGBM is trained for five quantiles of the yield with the history of the municipalities, and its limits are moved by the errors of earlier test years. It was chosen among three methods by its pinball loss, which grows when a range is wrong or too wide; choosing with the same years makes it look slightly better than it is. The wide range should contain 80% of the yields and the narrow one, 50%:

| Crop | Method | Years | Pinball loss | % in wide range | % in narrow range | Mean width, t/ha |
| --- | --- | --- | --- | --- | --- | --- |
| coffee | ridge + past errors | all | 0.0744 | 73 | 39 | 0.53 |
| coffee | ridge + past errors | 2016-2018 | 0.0619 | 72 | 47 | 0.46 |
| coffee | ridge + past errors | 2019-2025 | 0.0795 | 73 | 35 | 0.55 |
| coffee | lgbm quantiles | all | 0.0792 | 61 | 27 | 0.41 |
| coffee | lgbm quantiles | 2016-2018 | 0.0629 | 59 | 40 | 0.33 |
| coffee | lgbm quantiles | 2019-2025 | 0.0859 | 62 | 22 | 0.44 |
| coffee | lgbm quantiles + past errors | all | 0.0761 | 80 | 41 | 0.68 |
| coffee | lgbm quantiles + past errors | 2016-2018 | 0.0625 | 78 | 53 | 0.56 |
| coffee | lgbm quantiles + past errors | 2019-2025 | 0.0817 | 81 | 36 | 0.72 |
| cocoa | ridge + past errors | all | 0.0355 | 79 | 48 | 0.26 |
| cocoa | ridge + past errors | 2016-2018 | 0.0266 | 84 | 55 | 0.25 |
| cocoa | ridge + past errors | 2019-2025 | 0.0390 | 77 | 46 | 0.27 |
| cocoa | lgbm quantiles | all | 0.0326 | 76 | 51 | 0.25 |
| cocoa | lgbm quantiles | 2016-2018 | 0.0231 | 79 | 53 | 0.21 |
| cocoa | lgbm quantiles | 2019-2025 | 0.0364 | 75 | 50 | 0.27 |
| cocoa | lgbm quantiles + past errors | all | 0.0326 | 79 | 50 | 0.27 |
| cocoa | lgbm quantiles + past errors | 2016-2018 | 0.0231 | 81 | 50 | 0.21 |
| cocoa | lgbm quantiles + past errors | 2019-2025 | 0.0364 | 79 | 50 | 0.29 |

Test of the chosen method (lgbm quantiles + past errors). R² and MAE without the model are those of repeating the previous year:

| Crop | Years | n | % in wide range | R² without | R² with | Change | Reading | MAE without | MAE with |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| coffee | all | 6159 | 80 | 0.26 | 0.22 | -0.041 (95% CI: -0.174 to 0.158) | not distinguishable from zero | 0.178 | 0.205 |
| coffee | without 2019 | 5559 | 84 | 0.36 | 0.29 | -0.062 (95% CI: -0.199 to 0.140) | not distinguishable from zero | 0.162 | 0.195 |
| coffee | 2016-2018 | 1792 | 78 | 0.59 | 0.42 | -0.169 (95% CI: -0.435 to 0.039) | not distinguishable from zero | 0.102 | 0.146 |
| coffee | 2019-2025 | 4367 | 81 | 0.15 | 0.15 | -0.001 (95% CI: -0.155 to 0.251) | not distinguishable from zero | 0.209 | 0.230 |
| coffee | without uniform-adjustment years | 3718 | 73 | 0.15 | 0.21 | 0.054 (95% CI: -0.130 to 0.355) | not distinguishable from zero | 0.208 | 0.220 |
| cocoa | all | 5407 | 79 | 0.36 | 0.40 | 0.045 (95% CI: -0.016 to 0.123) | not distinguishable from zero | 0.073 | 0.080 |
| cocoa | without 2019 | 4892 | 83 | 0.47 | 0.50 | 0.029 (95% CI: -0.031 to 0.102) | not distinguishable from zero | 0.063 | 0.072 |
| cocoa | 2016-2018 | 1537 | 81 | 0.69 | 0.68 | -0.010 (95% CI: -0.047 to 0.039) | not distinguishable from zero | 0.046 | 0.054 |
| cocoa | 2019-2025 | 3870 | 79 | 0.24 | 0.30 | 0.063 (95% CI: -0.016 to 0.172) | not distinguishable from zero | 0.084 | 0.090 |

Percentage of yields inside, below and above the wide range. A whole year can go wrong at once, because many municipalities change together:

| Crop | Year | % in range | % below | % above |
| --- | --- | --- | --- | --- |
| coffee | 2016 | 98 | 0 | 2 |
| coffee | 2017 | 39 | 31 | 30 |
| coffee | 2018 | 96 | 0 | 3 |
| coffee | 2019 | 45 | 8 | 48 |
| coffee | 2020 | 86 | 13 | 1 |
| coffee | 2021 | 91 | 0 | 8 |
| coffee | 2022 | 85 | 12 | 3 |
| coffee | 2023 | 88 | 5 | 7 |
| coffee | 2024 | 79 | 1 | 20 |
| coffee | 2025 | 89 | 6 | 4 |
| cocoa | 2016 | 76 | 14 | 9 |
| cocoa | 2017 | 79 | 9 | 11 |
| cocoa | 2018 | 86 | 3 | 11 |
| cocoa | 2019 | 47 | 33 | 20 |
| cocoa | 2020 | 81 | 11 | 8 |
| cocoa | 2021 | 75 | 6 | 19 |
| cocoa | 2022 | 86 | 6 | 8 |
| cocoa | 2023 | 89 | 4 | 7 |
| cocoa | 2024 | 90 | 5 | 4 |
| cocoa | 2025 | 82 | 5 | 13 |

The rule that was set before the first test only showed the forecast of a crop when the wide range contained at least 75% of the yields, in all the years and in the recent ones, and the central value provably improved on repeating the previous year. Would it be met now? Coffee, no; cocoa, no. The app shows the forecast anyway, with these figures next to it; the reason is in DECISIONS.md.

The same method, with its own models for each number of years ahead and only with what was known when each forecast was made. The ranges keep their share because they widen. A simple range uses the last yield of the municipality with its earlier errors, or the yields of the whole country:

| Crop | Years ahead | Tested years | % in wide range | Worst year | Mean width, t/ha | Pinball loss | Loss, last yield | Loss, country | Meets the rule | Shown |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| coffee | 1 | 10 | 80 | 39 (2017) | 0.68 | 0.0761 | 0.0731 | 0.0988 | no | yes |
| coffee | 2 | 8 | 81 | 59 (2018) | 0.86 | 0.0952 | 0.1092 | 0.1028 | yes | yes |
| coffee | 3 | 6 | 85 | 77 (2025) | 0.99 | 0.1027 | 0.1397 | 0.0980 | no | no |
| coffee | 4 | 4 | 84 | 80 (2023) | 1.11 | 0.1103 | 0.1660 | 0.1048 | no | no |
| coffee | 5 | 2 | 90 | 89 (2025) | 1.31 | 0.1091 | 0.1547 | 0.1249 | no | no |
| cocoa | 1 | 10 | 79 | 47 (2019) | 0.27 | 0.0326 | 0.0338 | 0.0507 | yes | yes |
| cocoa | 2 | 8 | 78 | 57 (2020) | 0.40 | 0.0451 | 0.0497 | 0.0514 | yes | yes |
| cocoa | 3 | 6 | 80 | 66 (2020) | 0.47 | 0.0511 | 0.0578 | 0.0528 | yes | yes |
| cocoa | 4 | 4 | 83 | 76 (2022) | 0.50 | 0.0539 | 0.0622 | 0.0556 | yes | yes |
| cocoa | 5 | 2 | 83 | 83 (2025) | 0.52 | 0.0579 | 0.0690 | 0.0594 | no | no |

A year is shown when it has at least 4 tested years, its range contained at least 75% of the yields, its pinball loss is lower than that of both simple ranges and the years before it are shown too. The next year is always shown, as explained above.

**Which of two municipalities would yield more.** Every two municipalities of the same tested year are compared. The favorite is the one with the higher central value: it scores 100 when it yields more, 50 when they tie and 0 otherwise, so guessing gives 50. "own figures" leaves out the pairs with a yield copied from the previous year or adjusted like the rest of the country. The simple rule chooses the one with the higher last known yield:

| Crop | Years ahead | Figures | Tested years | Pairs | Score | Simple rule | Change | Favorite named |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| coffee | 1 | own figures | 10 | 991172 | 66.1 (95% CI: 62.8 to 70.0) | 67.5 | -1.4 (95% CI: -3.7 to 0.4) | yes |
| coffee | 1 | all | 10 | 1894746 | 74.8 (95% CI: 68.4 to 81.2) | 79.0 | -4.2 (95% CI: -6.4 to -1.9) | yes |
| coffee | 2 | own figures | 8 | 809897 | 62.8 (95% CI: 60.4 to 65.0) | 63.0 | -0.2 (95% CI: -4.1 to 2.9) | yes |
| coffee | 2 | all | 8 | 1515442 | 64.2 (95% CI: 61.4 to 67.8) | 66.5 | -2.2 (95% CI: -5.8 to 1.1) | yes |
| cocoa | 1 | own figures | 10 | 348589 | 60.5 (95% CI: 54.6 to 69.6) | 60.7 | -0.2 (95% CI: -0.7 to 0.4) | yes |
| cocoa | 1 | all | 10 | 1462046 | 76.4 (95% CI: 69.4 to 82.1) | 77.1 | -0.7 (95% CI: -1.2 to -0.3) | yes |
| cocoa | 2 | own figures | 8 | 280634 | 55.2 (95% CI: 51.8 to 61.3) | 55.8 | -0.6 (95% CI: -2.0 to 0.6) | yes |
| cocoa | 2 | all | 8 | 1163797 | 66.5 (95% CI: 59.8 to 73.1) | 68.0 | -1.5 (95% CI: -2.5 to -0.5) | yes |
| cocoa | 3 | own figures | 6 | 171347 | 55.8 (95% CI: 52.7 to 59.9) | 54.8 | 0.9 (95% CI: -1.3 to 2.6) | yes |
| cocoa | 3 | all | 6 | 876790 | 59.6 (95% CI: 55.6 to 64.2) | 62.0 | -2.4 (95% CI: -5.3 to 0.3) | yes |
| cocoa | 4 | own figures | 4 | 64993 | 56.7 (95% CI: 52.8 to 61.4) | 57.9 | -1.2 (95% CI: -5.2 to 1.6) | yes |
| cocoa | 4 | all | 4 | 585166 | 57.9 (95% CI: 54.6 to 61.5) | 60.2 | -2.4 (95% CI: -5.1 to 0.2) | yes |

A favorite is named when its score is provably above 50 in both counts and the simple rule is not provably better. The next table tests the limits. Lower risk: how much more often the municipality with the lower lower limit ended below the higher one of the two. Higher potential: how much more often the one with the higher upper limit ended above the lower one of the two. Both are in percentage points, and each is named when it is provably above zero in both counts:

| Crop | Years ahead | Figures | Lower risk | Named | Higher potential | Named |
| --- | --- | --- | --- | --- | --- | --- |
| coffee | 1 | own figures | 15.4 (95% CI: 8.9 to 22.8) | yes | 8.8 (95% CI: 3.9 to 15.8) | yes |
| coffee | 1 | all | 19.4 (95% CI: 12.5 to 27.8) | yes | 16.6 (95% CI: 7.9 to 27.1) | yes |
| coffee | 2 | own figures | 10.5 (95% CI: 4.1 to 16.4) | yes | 2.3 (95% CI: -1.0 to 7.2) | no |
| coffee | 2 | all | 9.6 (95% CI: 5.5 to 14.4) | yes | 7.6 (95% CI: 0.8 to 16.5) | no |
| cocoa | 1 | own figures | 13.4 (95% CI: 7.6 to 22.7) | yes | 14.0 (95% CI: 7.0 to 24.1) | yes |
| cocoa | 1 | all | 32.8 (95% CI: 24.0 to 41.4) | yes | 33.7 (95% CI: 25.2 to 42.0) | yes |
| cocoa | 2 | own figures | 4.5 (95% CI: 1.0 to 9.2) | yes | 5.8 (95% CI: 1.5 to 12.0) | yes |
| cocoa | 2 | all | 10.9 (95% CI: 6.0 to 17.2) | yes | 14.6 (95% CI: 8.9 to 21.2) | yes |
| cocoa | 3 | own figures | 5.3 (95% CI: 0.8 to 9.5) | yes | 5.2 (95% CI: 0.5 to 11.6) | yes |
| cocoa | 3 | all | 4.6 (95% CI: 1.9 to 7.4) | yes | 7.7 (95% CI: 4.1 to 11.3) | yes |
| cocoa | 4 | own figures | 3.8 (95% CI: -1.1 to 7.7) | no | 9.3 (95% CI: 3.8 to 15.0) | yes |
| cocoa | 4 | all | 3.2 (95% CI: 0.4 to 6.1) | no | 7.9 (95% CI: 4.5 to 11.1) | yes |

Pairs by difference between their central values, with "own figures". The favorite is clear from 70% of wins and slight from 60%, if its score is provably above 50:

| Crop | Years ahead | Difference | Pairs | % wins | % ties | Score | Favorite |
| --- | --- | --- | --- | --- | --- | --- | --- |
| coffee | 1 | from 0% | 225339 | 52.6 | 4.9 | 55.1 (95% CI: 53.4 to 56.6) | tied |
| coffee | 1 | from 5% | 168863 | 59.9 | 4.0 | 61.9 (95% CI: 58.2 to 65.4) | tied |
| coffee | 1 | from 10% | 232181 | 65.9 | 3.1 | 67.5 (95% CI: 61.0 to 72.3) | slight |
| coffee | 1 | from 20% | 246662 | 71.7 | 2.4 | 72.9 (95% CI: 64.4 to 80.8) | clear |
| coffee | 1 | from 40% | 118127 | 74.8 | 2.4 | 76.1 (95% CI: 69.3 to 90.5) | clear |
| coffee | 2 | from 0% | 304032 | 53.8 | 3.4 | 55.5 (95% CI: 53.4 to 57.6) | tied |
| coffee | 2 | from 5% | 183052 | 60.4 | 3.1 | 61.9 (95% CI: 57.1 to 66.6) | slight |
| coffee | 2 | from 10% | 181000 | 64.2 | 3.2 | 65.8 (95% CI: 61.9 to 69.5) | slight |
| coffee | 2 | from 20% | 127932 | 73.4 | 3.0 | 74.9 (95% CI: 67.9 to 79.4) | clear |
| coffee | 2 | from 40% | 13881 | 80.1 | 1.5 | 80.8 (95% CI: 58.0 to 90.2) | clear |
| cocoa | 1 | from 0% | 51947 | 46.6 | 8.3 | 50.8 (95% CI: 48.3 to 53.8) | tied |
| cocoa | 1 | from 5% | 29132 | 50.5 | 7.9 | 54.4 (95% CI: 50.6 to 58.5) | tied |
| cocoa | 1 | from 10% | 74912 | 54.4 | 7.0 | 57.9 (95% CI: 54.2 to 63.5) | tied |
| cocoa | 1 | from 20% | 105714 | 58.8 | 7.2 | 62.4 (95% CI: 55.4 to 72.3) | tied |
| cocoa | 1 | from 40% | 86884 | 65.4 | 5.6 | 68.3 (95% CI: 56.3 to 84.8) | slight |
| cocoa | 2 | from 0% | 55845 | 47.2 | 8.0 | 51.2 (95% CI: 49.5 to 53.1) | tied |
| cocoa | 2 | from 5% | 35817 | 48.0 | 8.4 | 52.2 (95% CI: 49.7 to 56.0) | tied |
| cocoa | 2 | from 10% | 73645 | 52.3 | 7.7 | 56.1 (95% CI: 52.9 to 61.3) | tied |
| cocoa | 2 | from 20% | 79948 | 54.5 | 7.1 | 58.1 (95% CI: 53.0 to 67.9) | tied |
| cocoa | 2 | from 40% | 35379 | 53.2 | 6.0 | 56.2 (95% CI: 46.3 to 80.3) | tied |
| cocoa | 3 | from 0% | 41534 | 47.3 | 8.9 | 51.8 (95% CI: 49.4 to 54.1) | tied |
| cocoa | 3 | from 5% | 29948 | 50.3 | 8.7 | 54.6 (95% CI: 51.3 to 59.6) | tied |
| cocoa | 3 | from 10% | 47851 | 52.2 | 8.4 | 56.4 (95% CI: 52.2 to 62.9) | tied |
| cocoa | 3 | from 20% | 38611 | 53.4 | 7.9 | 57.4 (95% CI: 52.1 to 65.4) | tied |
| cocoa | 3 | from 40% | 13403 | 60.6 | 6.7 | 63.9 (95% CI: 53.8 to 74.3) | slight |
| cocoa | 4 | from 0% | 17095 | 45.6 | 10.8 | 51.0 (95% CI: 48.2 to 53.7) | tied |
| cocoa | 4 | from 5% | 13334 | 49.3 | 10.3 | 54.4 (95% CI: 50.4 to 59.9) | tied |
| cocoa | 4 | from 10% | 18875 | 53.4 | 10.6 | 58.7 (95% CI: 52.7 to 65.7) | tied |
| cocoa | 4 | from 20% | 11253 | 57.8 | 10.0 | 62.8 (95% CI: 55.2 to 77.3) | tied |
| cocoa | 4 | from 40% | 4436 | 56.4 | 10.0 | 61.4 (95% CI: 48.7 to 88.6) | tied |

The pairs share years and municipalities, so there is much less evidence than their number suggests. With few tested years the intervals are too narrow.

## Limits

- Yields are reported municipal estimates, not measurements in plots.
- The reporting system changed in 2019. A real change cannot be separated from one of method, which affects the old → new comparison.
- Climate is that of the municipal seat. NASA POWER uses cells of about 50 km, which in the mountains mix very different elevations. That it adds nothing here does not mean that climate does not affect the crop.
- There are few years: 19 of yields and 13 for testing. Climate changes almost equally in the whole country, so the effective sample is small.
- The harvest calendar only exists for recent years and was applied to all of them.
- Yield says nothing about costs, quality, prices or access.

## What could not be checked

- Why values are repeated or adjusted: the sources do not document it.
- Whether the coffee figures of 2020 in 23 municipalities are errors: their yield is a median of 0.22 times the lower of the previous and next years. They were kept.
- Age and variety of the crops, which strongly affect yield: there are no open data by municipality and year.
- Accuracy within a municipality: there are no data by plot.
- FINAGRO credit starts in 2020, so its test uses very few years.

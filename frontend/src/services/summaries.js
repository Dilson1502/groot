/**
 * @fileoverview Summarize the loaded data. No DOM access.
 */

/**
 * @import {
 *   BestLimit, ComparisonTest, Crop, Metadata, Outlook, Period, YearRecord,
 *   YieldForecast,
 * } from '../types.js'
 */

/** @type {Crop[]} */
export const CROPS = ['coffee', 'cocoa'];

/**
 * List the periods before and after the reporting system changed.
 * @type {Period[]}
 */
export const PERIODS = ['old', 'new'];

/** Tell the accuracy as times out of this number. */
export const TIMES = 10;

const PERCENT = 100;
/** Round the yearly rainfall to this many millimeters. */
const RAINFALL_ROUNDING_MM = 10;
/** Compare the limits with the decimals that the page shows. */
const YIELD_DECIMALS = 2;

/**
 * Compute what percentage of a total a part is.
 * @param {number} part Part.
 * @param {number} total Total, other than zero.
 * @return {number} Percentage.
 */
export function computePercentage(part, total) {
  return (part / total) * PERCENT;
}

/**
 * Write the years covered by each period.
 * @param {Pick<Metadata, 'first_year'|'last_year'|'last_year_old_series'>
 *     } metadata Years of the data.
 * @return {Record<Period, string>} Years, by period.
 */
export function formatPeriods(metadata) {
  const {first_year: first, last_year: last} = metadata;
  const lastOld = metadata.last_year_old_series;
  return {old: `${first}-${lastOld}`, new: `${lastOld + 1}-${last}`};
}

/**
 * Add up the yearly rainfall, rounded to tens.
 * @param {number[]} monthly Millimeters of each month.
 * @return {number} Millimeters.
 */
export function sumYearlyRainfall(monthly) {
  const total = monthly.reduce((a, b) => a + b, 0);
  return Math.round(total / RAINFALL_ROUNDING_MM) * RAINFALL_ROUNDING_MM;
}

/**
 * Turn a percentage into times out of ten, to draw it.
 * @param {number} percentage Percentage.
 * @return {number} Whole number between 0 and 10.
 */
export function convertToTimesInTen(percentage) {
  return Math.round((percentage * TIMES) / PERCENT);
}

/**
 * Count the years whose yield is neither copied, adjusted nor discarded.
 * @param {YearRecord[]} history One record per reported year.
 * @return {number} Years with their own figure.
 */
export function countOwnYears(history) {
  return history.filter((r) => r.flag === '' && r.yield_t_ha !== null).length;
}

/**
 * Find the best limit, unless two look the same on the page.
 * @param {BestLimit[]} limits Limit of each municipality; at least two.
 * @return {BestLimit|null} The highest one.
 */
function findBestLimit(limits) {
  const [first, second] = [...limits].sort((a, b) => b.value - a.value);
  const [best, next] = [first, second].map(({value}) =>
    value.toFixed(YIELD_DECIMALS),
  );
  return best === next ? null : first;
}

/**
 * Tell what the test in past years allows to say about some municipalities.
 * @param {Array<{name: string, forecast: YieldForecast}>} compared Forecasts of
 *     the same year.
 * @param {ComparisonTest|null} test Test of that year.
 * @return {Outlook} What can be said; what cannot is null.
 */
export function compareForecasts(compared, test) {
  if (!test || compared.length < 2) {
    return {favorite: null, safest: null, highest: null};
  }
  const [first, second] = [...compared].sort(
    (a, b) => b.forecast.yield_t_ha - a.forecast.yield_t_ha,
  );
  const [high, low] = [first, second].map((c) => c.forecast.yield_t_ha);
  // Measure the difference against the mean of both.
  const gap = high > low ? (2 * PERCENT * (high - low)) / (high + low) : 0;
  const odds = test.odds.findLast((group) => group.min_gap_pct <= gap);
  return {
    favorite:
      test.favorite_supported && odds
        ? {
            first: first.name,
            second: second.name,
            isTied: high === low || odds.verdict === 'tied',
            // Round down, so that it never promises more than was measured.
            times: Math.floor((odds.win_pct * TIMES) / PERCENT),
          }
        : null,
    safest: test.floor_supported
      ? findBestLimit(
          compared.map(({name, forecast}) => ({
            name,
            value: forecast.low_t_ha,
          })),
        )
      : null,
    highest: test.ceiling_supported
      ? findBestLimit(
          compared.map(({name, forecast}) => ({
            name,
            value: forecast.high_t_ha,
          })),
        )
      : null,
  };
}

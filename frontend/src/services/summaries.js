/**
 * @fileoverview Small summaries of the loaded data. No DOM access.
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
 * Periods before and after the reporting system changed.
 * @type {Period[]}
 */
export const PERIODS = ['old', 'new'];

/**
 * Writes the years covered by each period.
 * @param {Pick<Metadata, 'first_year'|'last_year'|'last_year_old_series'>
 *     } metadata Years of the data.
 * @return {Record<Period, string>} Years, by period.
 */
export function periodLabels(metadata) {
  const {first_year: first, last_year: last} = metadata;
  const lastOld = metadata.last_year_old_series;
  return {old: `${first}-${lastOld}`, new: `${lastOld + 1}-${last}`};
}

/**
 * Adds up the yearly rainfall, rounded to tens.
 * @param {number[]} monthly Millimeters of each month.
 * @return {number} Millimeters.
 */
export function yearlyRainfall(monthly) {
  return Math.round(monthly.reduce((a, b) => a + b, 0) / 10) * 10;
}

/**
 * Turns a percentage into times out of ten, to draw it.
 * @param {number} percentage Percentage.
 * @return {number} Whole number between 0 and 10.
 */
export function timesInTen(percentage) {
  return Math.round(percentage / 10);
}

/**
 * Counts the years whose yield is neither copied, adjusted nor discarded.
 * @param {YearRecord[]} history One record per reported year.
 * @return {number} Years with their own figure.
 */
export function countOwnYears(history) {
  return history.filter((r) => r.flag === '' && r.yield_t_ha !== null).length;
}

/**
 * Finds the best limit, unless two look the same on the page.
 * @param {BestLimit[]} limits Limit of each municipality; at least two.
 * @return {BestLimit|null} The highest one.
 */
function bestLimit(limits) {
  const [first, second] = [...limits].sort((a, b) => b.value - a.value);
  return first.value.toFixed(2) === second.value.toFixed(2) ? null : first;
}

/**
 * Tells what the test in past years allows to say about some municipalities.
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
  const gap = high > low ? (200 * (high - low)) / (high + low) : 0;
  const odds = test.odds.findLast((group) => group.min_gap_pct <= gap);
  return {
    favorite:
      test.favorite_supported && odds
        ? {
            first: first.name,
            second: second.name,
            isTied: high === low || odds.verdict === 'tied',
            // Rounded down, so that it never promises more than was measured.
            times: Math.floor(odds.win_pct / 10),
          }
        : null,
    safest: test.floor_supported
      ? bestLimit(
          compared.map(({name, forecast}) => ({
            name,
            value: forecast.low_t_ha,
          })),
        )
      : null,
    highest: test.ceiling_supported
      ? bestLimit(
          compared.map(({name, forecast}) => ({
            name,
            value: forecast.high_t_ha,
          })),
        )
      : null,
  };
}

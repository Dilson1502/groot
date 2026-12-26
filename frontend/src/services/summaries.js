/**
 * @fileoverview Small summaries of the loaded data. No DOM access.
 */

/** @import {Crop, Metadata, Overlap, Period, YearRecord} from '../types.js' */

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
 * Tells how many pairs of ranges have values in common.
 * @param {Array<{low_t_ha: number, high_t_ha: number}>} ranges At least two.
 * @return {Overlap} Whether every pair, some or none overlap.
 */
export function rangeOverlap(ranges) {
  const pairs = ranges.flatMap((a, i) =>
    ranges
      .slice(i + 1)
      .map((b) => a.low_t_ha <= b.high_t_ha && b.low_t_ha <= a.high_t_ha),
  );
  if (pairs.every(Boolean)) return 'all';
  return pairs.some(Boolean) ? 'some' : 'none';
}

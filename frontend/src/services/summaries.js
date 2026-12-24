/**
 * @fileoverview Small summaries of the loaded data. No DOM access.
 */

/** @import {Crop, Metadata, Period} from '../types.js' */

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

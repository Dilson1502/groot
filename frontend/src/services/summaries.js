/**
 * @fileoverview Small summaries of the loaded data. No DOM access.
 */

/** @const {!Array<string>} Periods before and after the reporting system changed. */
export const PERIODS = ['old', 'new'];

/**
 * Years covered by each period.
 * @param {!Object} metadata
 * @return {{old: string, new: string}}
 */
export function periodLabels(metadata) {
  return {
    old: `${metadata.first_year}-${metadata.last_year_old_series}`,
    new: `${metadata.last_year_old_series + 1}-${metadata.last_year}`,
  };
}

/**
 * Yearly rainfall, rounded to tens.
 * @param {?Array<number>} monthly
 * @return {?number}
 */
export function yearlyRainfall(monthly) {
  return monthly && Math.round(monthly.reduce((a, b) => a + b, 0) / 10) * 10;
}

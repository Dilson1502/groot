/**
 * @fileoverview Place the years and yields of a chart. No DOM access.
 */

/** @import {Metadata, YearRecord, YieldForecast} from '../types.js' */

/**
 * @typedef {object} Scale
 * @property {number} width Width of the chart, in pixels.
 * @property {number} height Height of the chart, in pixels.
 * @property {number} left Left side of the drawing.
 * @property {number} right Right side of the drawing.
 * @property {number} top Upper side of the drawing.
 * @property {number} bottom Lower side of the drawing.
 * @property {number[]} years Every year, with the predicted ones.
 * @property {number[]} yields Values of the horizontal lines.
 * @property {number} decimals Decimals that those values need.
 * @property {(year: number) => number} x Position of a year.
 * @property {(value: number) => number} y Position of a yield.
 */

/** @typedef {YearRecord & {yield_t_ha: number}} KnownRecord */

/** Leave space for the labels, in pixels. */
const MARGIN = {left: 34, right: 40, top: 14, bottom: 26};
/**
 * Give this part of the width to the first predicted year and to each other.
 */
const FORECAST_SHARE = {first: 0.2, next: 0.07};
/** Separate the first year from the axis, in pixels. */
const FIRST_YEAR_GAP = 4;
/** Separate the lines by the smallest step, in t/ha, that fits the highest. */
const STEP = {quarter: 0.25, half: 0.5, one: 1, two: 2, five: 5};
const MAX_STEPS = 5;

/**
 * Tell whether a record has a yield.
 * @param {YearRecord} record Record of a year.
 * @return {record is KnownRecord} False when it was discarded.
 */
export function isKnown(record) {
  return record.yield_t_ha !== null;
}

/**
 * Find the highest value that a chart must reach.
 * @param {YearRecord[]} history Records of the years.
 * @param {YieldForecast[]} forecast Predicted years.
 * @return {number} Highest yield or limit, or 0 without any.
 */
export function findHighestValue(history, forecast) {
  return Math.max(
    0,
    ...history.map((record) => record.yield_t_ha ?? 0),
    ...forecast.map((year) => year.high_t_ha),
  );
}

/**
 * Create the scale of a chart. The predicted years are further apart, because
 * they are what people look for.
 * @param {{width: number, height: number}} size Size in pixels.
 * @param {Metadata} metadata Years covered by the data.
 * @param {number} ahead Predicted years.
 * @param {number} highest Highest value to show.
 * @return {Scale} The scale.
 */
export function createScale({width, height}, metadata, ahead, highest) {
  const {first_year: first, last_year: last} = metadata;
  const left = MARGIN.left;
  const right = width - MARGIN.right;
  const bottom = height - MARGIN.bottom;
  const share = ahead
    ? FORECAST_SHARE.first + FORECAST_SHARE.next * (ahead - 1)
    : 0;
  const start = left + FIRST_YEAR_GAP;
  const now = right - (right - start) * share;
  const step =
    Object.values(STEP).find((s) => highest / s <= MAX_STEPS) ?? STEP.five;
  const count = Math.max(1, Math.ceil(highest / step));
  return {
    width,
    height,
    left,
    right,
    top: MARGIN.top,
    bottom,
    years: Array.from({length: last + ahead - first + 1}, (_, i) => first + i),
    yields: Array.from({length: count + 1}, (_, i) => i * step),
    decimals: step < STEP.half ? 2 : 1,
    x: (year) =>
      year <= last
        ? start + ((year - first) / (last - first)) * (now - start)
        : now + ((year - last) / ahead) * (right - now),
    y: (value) => bottom - (value / (count * step)) * (bottom - MARGIN.top),
  };
}

/**
 * Find the year that is closest to a position.
 * @param {Scale} scale Scale of the chart.
 * @param {number} position Horizontal position, in pixels.
 * @return {number} The year.
 */
export function findNearestYear({years, x}, position) {
  return years.reduce((best, year) =>
    Math.abs(x(year) - position) < Math.abs(x(best) - position) ? year : best,
  );
}

/**
 * Choose the years that are written under a chart.
 * @param {Metadata} metadata Years covered by the data.
 * @param {number} ahead Predicted years.
 * @return {number[]} First year, a middle one, the change of reporting system
 *     and the predicted ones or, without them, the last one.
 */
export function chooseLabeledYears(metadata, ahead) {
  const {first_year: first, last_year: last} = metadata;
  const change = metadata.last_year_old_series + 1;
  const next = Array.from({length: ahead}, (_, i) => last + 1 + i);
  return [
    first,
    Math.floor((first + change) / 2),
    change,
    ...(ahead ? next : [last]),
  ];
}

/**
 * Join consecutive years with a line, except where the series breaks.
 * @param {KnownRecord[]} known Records with a yield.
 * @param {Scale} scale Scale of the chart.
 * @param {number} lastOld Last year of the old series.
 * @return {string} Value for the `d` attribute.
 */
export function buildHistoryPath(known, {x, y}, lastOld) {
  return known
    .map(({year, yield_t_ha: value}, i) => {
      const follows = i > 0 && known[i - 1].year === year - 1;
      const command = follows && year !== lastOld + 1 ? 'L' : 'M';
      return `${command}${x(year).toFixed(1)} ${y(value).toFixed(1)}`;
    })
    .join('');
}

/**
 * Draw the outline of a band that opens from the last known yield, or a line
 * when there is no lower end.
 * @param {YieldForecast[]} forecast Forecast of each year; at least one.
 * @param {KnownRecord} start Last known yield.
 * @param {Scale} scale Scale of the chart.
 * @param {(year: YieldForecast) => number} high Chooses the upper end.
 * @param {(year: YieldForecast) => number} [low] Chooses the lower end.
 * @return {string} Value for the `d` attribute.
 */
export function buildFanPath(forecast, start, {x, y}, high, low) {
  /**
   * Write a position.
   * @param {number} year Year.
   * @param {number} value Yield.
   * @return {string} Coordinates.
   */
  const formatPoint = (year, value) =>
    `${x(year).toFixed(1)} ${y(value).toFixed(1)}`;
  const upper = forecast.map((f) => formatPoint(f.year, high(f)));
  const lower = low ? forecast.map((f) => formatPoint(f.year, low(f))) : [];
  const edge = [
    formatPoint(start.year, start.yield_t_ha),
    ...upper,
    ...lower.reverse(),
  ];
  return `M${edge.join('L')}${low ? 'Z' : ''}`;
}

/**
 * @fileoverview History and forecast of the compared sites in one chart.
 */

import {messages} from '../i18n/index.js';
import {
  axisEnd,
  fanPath,
  figure,
  historyPath,
  PLOT,
  verticalAxis,
  WIDTH,
  yearAreas,
  yearAxis,
  yearScale,
} from './charts.js';
import {h, s} from './dom.js';

/** @import {Metadata, YieldForecast} from '../types.js' */
/** @import {KnownRecord} from './charts.js' */

/**
 * @typedef {object} Series
 * @property {string} name Name of the site.
 * @property {number} slot Color and shape of the site.
 * @property {KnownRecord[]} known Records with a yield; at least one.
 * @property {YieldForecast[]} forecast Forecast of the next years.
 */

/** Shapes around the origin, so that color is not the only difference. */
const SHAPES = [
  'M-4 0a4 4 0 1 0 8 0a4 4 0 1 0 -8 0Z',
  'M-4 -4H4V4H-4Z',
  'M0 -5L5 4H-5Z',
  'M0 -5.5L5.5 0L0 5.5L-5.5 0Z',
];

/**
 * Draws the mark of a site.
 * @param {number} slot Color and shape of the site.
 * @param {number} x Horizontal position.
 * @param {number} y Vertical position.
 * @return {SVGElement} The mark.
 */
function mark(slot, x, y) {
  return s('path', {
    class: `site-mark site-${slot}`,
    d: SHAPES[slot],
    transform: `translate(${x} ${y})`,
  });
}

/**
 * Draws the mark of a site next to its name.
 * @param {number} slot Color and shape of the site.
 * @return {SVGElement} A small drawing.
 */
export function siteSample(slot) {
  const box = {'viewBox': '0 0 12 12', 'class': 'sample', 'aria-hidden': true};
  return s('svg', box, mark(slot, 6, 6));
}

/**
 * Writes what a site yielded in a year or may yield.
 * @param {Series} series Site.
 * @param {number} year Year.
 * @return {string|null} Yield or limits, or null when there are none.
 */
function valueIn({known, forecast}, year) {
  const past = known.find((record) => record.year === year);
  if (past) return messages.formatNumber(past.yield_t_ha, 2);
  const next = forecast.find((values) => values.year === year);
  return next ? messages.formatRange(next.low_t_ha, next.high_t_ha) : null;
}

/**
 * Draws a site: its history, the limits of its forecast and its central value.
 * @param {Series} series Site.
 * @param {(year: number) => number} x Position of a year.
 * @param {(value: number) => number} y Position of a yield.
 * @param {number} lastOld Last year of the old series.
 * @return {{band: SVGElement|null, lines: SVGElement[]}} The band goes behind
 *     the lines of every site.
 */
function drawSite({slot, known, forecast}, x, y, lastOld) {
  const latest = known[known.length - 1];
  const start = {x: x(latest.year), y: y(latest.yield_t_ha)};
  const style = `site-${slot}`;
  const lines = [
    s('path', {
      class: `site-line ${style}`,
      d: historyPath(known, x, y, lastOld),
    }),
  ];
  if (!forecast.length) {
    return {band: null, lines: [...lines, mark(slot, start.x, start.y)]};
  }
  const last = forecast[forecast.length - 1];
  const band = fanPath(
    forecast,
    start,
    x,
    y,
    (year) => year.high_t_ha,
    (year) => year.low_t_ha,
  );
  const center = fanPath(forecast, start, x, y, (year) => year.yield_t_ha);
  lines.push(
    s('path', {class: `site-line site-center ${style}`, d: center}),
    mark(slot, start.x, start.y),
    mark(slot, x(last.year), y(last.yield_t_ha)),
  );
  return {band: s('path', {class: `site-band ${style}`, d: band}), lines};
}

/**
 * Draws the yields of several sites, one over the other.
 * @param {Series[]} series Sites; at least one.
 * @param {Metadata} metadata Years covered by the data.
 * @return {HTMLElement} The figure.
 */
export function comparisonChart(series, metadata) {
  const bottom = 184;
  const title = messages.COMPARISON.chartTitle;
  const ahead = Math.max(...series.map(({forecast}) => forecast.length));
  const highest = Math.max(
    ...series.flatMap(({known, forecast}) => [
      ...known.map((record) => record.yield_t_ha),
      ...forecast.map((year) => year.high_t_ha),
    ]),
  );
  const max = axisEnd(highest, 0.5);
  const x = yearScale(metadata, ahead);
  /**
   * Places a yield.
   * @param {number} value Yield.
   * @return {number} Vertical position.
   */
  const y = (value) => bottom - (value / max) * (bottom - PLOT.top);
  const drawn = series.map((site) =>
    drawSite(site, x, y, metadata.last_year_old_series),
  );
  const count = metadata.last_year + ahead - metadata.first_year + 1;
  const years = Array.from({length: count}, (_, i) => metadata.first_year + i);
  const details = years.map((year) => {
    const values = series.flatMap((site) => {
      const value = valueIn(site, year);
      return value ? [`${site.name}: ${value}`] : [];
    });
    return {year, text: `${year}. ${values.join('; ')}`};
  });
  const svg = s(
    'svg',
    {'viewBox': `0 0 ${WIDTH} 210`, 'role': 'img', 'aria-label': title},
    verticalAxis(max, max > 2 ? 1 : 0.5, y, 1),
    yearAxis(metadata, ahead, x, bottom),
    drawn.map(({band}) => band),
    drawn.flatMap(({lines}) => lines),
    yearAreas(details, x, bottom),
  );
  const legend = h(
    'ul',
    {class: 'legend'},
    series.map(({slot, name}) => h('li', {}, siteSample(slot), name)),
  );
  return figure(
    title,
    svg,
    legend,
    [messages.COMPARISON.year, ...series.map(({name}) => name)],
    years.map((year) => [
      String(year),
      ...series.map((site) => valueIn(site, year) ?? messages.CHARTS.noValue),
    ]),
  );
}

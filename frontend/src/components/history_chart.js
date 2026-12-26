/**
 * @fileoverview Draw the history and forecast of a municipality.
 */

import {messages} from '../i18n/index.js';
import {buildFanPath, buildHistoryPath, isKnown} from './chart_scale.js';
import {s} from './dom.js';

/** @import {Metadata, YearRecord, YieldForecast} from '../types.js' */
/** @import {KnownRecord, Scale} from './chart_scale.js' */
/** @import {Painter} from './year_chart.js' */

/** Measure the marks and the space around the labels, in pixels. */
const LIMIT_HALF_WIDTH = 5;
const LABEL_GAP = 8;
const HALF_LINE = 8;
const BASELINE_SHIFT = 4;
const RADIUS = {chosen: 5, other: 3};

/**
 * Draw the possible values of the next years: two bands that open from the
 * last known yield and the central values.
 * @param {YieldForecast[]} forecast Forecast of each year; at least one.
 * @param {KnownRecord} start Last known yield.
 * @param {Scale} scale Scale of the chart.
 * @return {SVGElement[]} The marks.
 */
function drawFan(forecast, start, scale) {
  const outer = buildFanPath(
    forecast,
    start,
    scale,
    (year) => year.high_t_ha,
    (year) => year.low_t_ha,
  );
  const inner = buildFanPath(
    forecast,
    start,
    scale,
    (year) => year.inner_high_t_ha,
    (year) => year.inner_low_t_ha,
  );
  const center = buildFanPath(
    forecast,
    start,
    scale,
    (year) => year.yield_t_ha,
  );
  return [
    s('path', {class: 'fan-outer', d: outer}),
    s('path', {class: 'fan-inner', d: inner}),
    s('path', {class: 'fan-center', d: center}),
  ];
}

/**
 * Mark the limits of a predicted year, with their values.
 * @param {YieldForecast} forecast Forecast of the year.
 * @param {Scale} scale Scale of the chart.
 * @return {SVGElement[]} The marks.
 */
function drawLimits({year, low_t_ha: low, high_t_ha: high}, {x, y}) {
  const center = x(year);
  const [top, bottom] = [y(high), y(low)];
  const middle = (top + bottom) / 2;
  const ends = [top, bottom]
    .map((v) => `M${center - LIMIT_HALF_WIDTH} ${v}h${2 * LIMIT_HALF_WIDTH}`)
    .join('');
  const labels = [
    // Keep them at least a line apart when the range is narrow.
    [high, Math.min(top, middle - HALF_LINE)],
    [low, Math.max(bottom, middle + HALF_LINE)],
  ].map(([value, height]) =>
    s(
      'text',
      {class: 'fan-limit', x: center + LABEL_GAP, y: height + BASELINE_SHIFT},
      messages.formatNumber(value, 2),
    ),
  );
  const line = `${ends}M${center} ${top}V${bottom}`;
  return [s('path', {class: 'fan-range', d: line}), ...labels];
}

/**
 * Prepare the drawing of a municipality. A hollow mark is a figure that was
 * copied or adjusted: the shape says it, not only the color.
 * @param {YearRecord[]} history One record per reported year.
 * @param {YieldForecast[]} forecast Forecast of the years after the last one.
 * @param {Metadata} metadata Years covered by the data.
 * @return {Painter} Draws the marks.
 */
export function createHistoryPainter(history, forecast, metadata) {
  const known = history.filter(isKnown);
  const latest = known.at(-1);
  return (scale, year) => {
    const chosen = forecast.find((values) => values.year === year);
    const d = buildHistoryPath(known, scale, metadata.last_year_old_series);
    return [
      ...(latest && forecast.length ? drawFan(forecast, latest, scale) : []),
      s('path', {class: 'series', d}),
      ...known.map((record) =>
        s('circle', {
          class: record.flag ? 'hollow' : 'solid',
          cx: scale.x(record.year),
          cy: scale.y(record.yield_t_ha),
          r: record.year === year ? RADIUS.chosen : RADIUS.other,
        }),
      ),
      ...(chosen ? drawLimits(chosen, scale) : []),
    ];
  };
}

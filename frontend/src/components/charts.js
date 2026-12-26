/**
 * @fileoverview Small SVG charts. Each one has an equivalent table.
 */

import {messages} from '../i18n/index.js';
import {h, s, table} from './dom.js';

/** @import {Metadata, YearRecord, YieldForecast} from '../types.js' */
/** @typedef {YearRecord & {yield_t_ha: number}} KnownRecord */

export const WIDTH = 340;
export const PLOT = {left: 34, right: 332, top: 10};
/** Room for the forecast: the fan, by its years, and the last limits. */
const FAN = {base: 28, year: 18, labels: 30};

/**
 * Wraps a chart with its title, hover text and table.
 * @param {string} title Title.
 * @param {SVGElement} svg Chart. Its `data-detail` areas show a text.
 * @param {HTMLElement|null} legend Legend.
 * @param {string[]} headers Titles of the columns of the table.
 * @param {string[][]} rows Rows of the table.
 * @return {HTMLElement} The figure.
 */
export function figure(title, svg, legend, headers, rows) {
  const detail = h('p', {'class': 'detail', 'aria-hidden': 'true'}, ' ');
  for (const area of svg.querySelectorAll('[data-detail]')) {
    area.addEventListener('pointerenter', () => {
      detail.textContent = area.getAttribute('data-detail');
    });
  }
  svg.addEventListener('pointerleave', () => {
    detail.textContent = ' ';
  });
  const data = h(
    'details',
    {},
    h('summary', {}, messages.CHARTS.showTable),
    h('div', {class: 'table-scroll'}, table(headers, rows)),
  );
  const caption = h('figcaption', {}, title);
  return h('figure', {class: 'chart'}, caption, svg, detail, legend, data);
}

/**
 * Rounds up to a comfortable end for the axis.
 * @param {number} value Highest value.
 * @param {number} step Distance between lines.
 * @return {number} End of the axis.
 */
export function axisEnd(value, step) {
  return Math.max(step, Math.ceil(value / step) * step);
}

/**
 * Draws the lines and labels of the vertical axis.
 * @param {number} max End of the axis.
 * @param {number} step Distance between lines.
 * @param {(value: number) => number} y Position of a value.
 * @param {number} decimals Decimals of the labels.
 * @return {SVGElement[]} Lines and labels.
 */
export function verticalAxis(max, step, y, decimals) {
  const nodes = [];
  for (let v = 0; v <= max + 1e-9; v += step) {
    const line = {x1: PLOT.left, x2: PLOT.right, y1: y(v), y2: y(v)};
    const label = {'x': PLOT.left - 6, 'y': y(v) + 4, 'text-anchor': 'end'};
    nodes.push(
      s('line', {class: 'grid', ...line}),
      s('text', {class: 'axis', ...label}, messages.formatNumber(v, decimals)),
    );
  }
  return nodes;
}

/**
 * Draws a point of the history. The shape tells the quality of the data, not
 * only the color.
 * @param {number} x Horizontal position.
 * @param {number} y Vertical position.
 * @param {string} flag Flag of the record.
 * @return {SVGElement} The mark.
 */
function historyMark(x, y, flag) {
  if (flag === 'adjusted') {
    const box = {x: x - 4, y: y - 4, width: 8, height: 8};
    return s('rect', {class: 'hollow', ...box});
  }
  const style = flag === 'copied' ? 'hollow' : 'solid';
  return s('circle', {class: style, cx: x, cy: y, r: 4});
}

/**
 * Builds a row of the table that goes with the history.
 * @param {YearRecord} record Record of a year.
 * @return {string[]} Cells.
 */
function historyRow({year, yield_t_ha: value, harvested_ha: area, flag}) {
  return [
    String(year),
    value === null ? messages.CHARTS.noValue : messages.formatNumber(value, 2),
    area === null ? '' : messages.formatNumber(area),
    messages.RECORD_FLAG[flag] ?? messages.DISCARD_REASON[flag] ?? flag,
  ];
}

/**
 * Tells whether a record has a yield.
 * @param {YearRecord} record Record of a year.
 * @return {record is KnownRecord} False when it was discarded.
 */
export function isKnown(record) {
  return record.yield_t_ha !== null;
}

/**
 * Joins consecutive years with a line, except where the series breaks.
 * @param {KnownRecord[]} known Records with a yield.
 * @param {(year: number) => number} x Position of a year.
 * @param {(value: number) => number} y Position of a yield.
 * @param {number} lastOld Last year of the old series.
 * @return {string} Value for the `d` attribute.
 */
export function historyPath(known, x, y, lastOld) {
  return known
    .map(({year, yield_t_ha: value}, i) => {
      const follows = i > 0 && known[i - 1].year === year - 1;
      const command = follows && year !== lastOld + 1 ? 'L' : 'M';
      return `${command}${x(year).toFixed(1)} ${y(value).toFixed(1)}`;
    })
    .join('');
}

/**
 * Explains the marks of the history.
 * @param {boolean} withForecast Whether the chart has a fan.
 * @return {HTMLElement} The legend.
 */
function historyLegend(withForecast) {
  const box = {'viewBox': '0 0 12 12', 'class': 'sample', 'aria-hidden': true};
  const items = Object.entries(messages.RECORD_FLAG).map(([flag, text]) =>
    h('li', {}, s('svg', box, historyMark(6, 6, flag)), text),
  );
  if (withForecast) {
    const band = {x: 0, y: 1, width: 12, height: 10};
    const styles = ['fan-outer', 'fan-inner'];
    messages.CHARTS.forecastBands.forEach((text, i) => {
      const sample = s('rect', {class: styles[i], ...band});
      items.push(h('li', {}, s('svg', box, sample), text));
    });
  }
  return h('ul', {class: 'legend'}, items);
}

/**
 * Creates the horizontal scale of the years. The predicted ones are further
 * apart, and leave room for the labels of the last limits.
 * @param {Metadata} metadata Years covered by the data.
 * @param {number} ahead Predicted years.
 * @return {(year: number) => number} Gives the position of a year.
 */
export function yearScale({first_year: first, last_year: last}, ahead) {
  const fanWidth = ahead ? FAN.base + FAN.year * ahead : 0;
  const room = ahead ? fanWidth + FAN.labels : 0;
  const width = PLOT.right - PLOT.left - 16 - room;
  return (year) => {
    const known = Math.min(year, last);
    const past = ((known - first) / (last - first)) * width;
    const future = ((year - known) / Math.max(ahead, 1)) * fanWidth;
    return PLOT.left + 8 + past + future;
  };
}

/**
 * Draws the labels of the main years and the line where the series breaks.
 * @param {Metadata} metadata Years covered by the data.
 * @param {number} ahead Predicted years.
 * @param {(year: number) => number} x Position of a year.
 * @param {number} bottom Position of the horizontal axis.
 * @return {SVGElement[]} Line and labels.
 */
export function yearAxis(metadata, ahead, x, bottom) {
  const {first_year: first, last_year: last} = metadata;
  const lastOld = metadata.last_year_old_series;
  const change = (x(lastOld) + x(lastOld + 1)) / 2;
  const middle = Math.floor((first + lastOld + 1) / 2);
  const ticks = [first, middle, lastOld + 1, last];
  if (ahead) ticks.push(last + ahead);
  const line = {x1: change, x2: change, y1: PLOT.top, y2: bottom};
  return [
    s('line', {class: 'break', ...line}),
    ...ticks.map((year) => {
      const place = {'x': x(year), 'y': bottom + 18, 'text-anchor': 'middle'};
      return s('text', {class: 'axis', ...place}, String(year));
    }),
  ];
}

/**
 * Creates the areas that show the text of each year.
 * @param {Array<{year: number, text: string}>} details Texts.
 * @param {(year: number) => number} x Position of a year.
 * @param {number} bottom Position of the horizontal axis.
 * @return {SVGElement[]} Invisible areas.
 */
export function yearAreas(details, x, bottom) {
  return details.map(({year, text}) =>
    s('rect', {
      'class': 'hit-area',
      'x': x(year) - 8,
      'y': PLOT.top,
      'width': 16,
      'height': bottom - PLOT.top,
      'data-detail': text,
    }),
  );
}

/**
 * Draws the outline of a band that opens from the last known yield, or a line
 * when both ends are the same.
 * @param {YieldForecast[]} forecast Forecast of each year; at least one.
 * @param {{x: number, y: number}} start Position of the last known yield.
 * @param {(year: number) => number} x Position of a year.
 * @param {(value: number) => number} y Position of a yield.
 * @param {(year: YieldForecast) => number} high Chooses the upper end.
 * @param {(year: YieldForecast) => number} [low] Chooses the lower end.
 * @return {string} Value for the `d` attribute.
 */
export function fanPath(forecast, start, x, y, high, low) {
  /**
   * Writes the position of a value of each year.
   * @param {(year: YieldForecast) => number} value Chooses the value.
   * @return {string[]} Coordinates.
   */
  const points = (value) =>
    forecast.map((year) => `${x(year.year)} ${y(value(year))}`);
  const back = low ? points(low).reverse() : [];
  const edge = [`${start.x} ${start.y}`, ...points(high), ...back];
  return `M${edge.join('L')}${low ? 'Z' : ''}`;
}

/**
 * Draws the possible values of the next years: two bands that open from the
 * last known yield, the central values and the last limits in figures.
 * @param {YieldForecast[]} forecast Forecast of each year; at least one.
 * @param {{x: number, y: number}} start Position of the last known yield.
 * @param {(year: number) => number} x Position of a predicted year.
 * @param {(value: number) => number} y Position of a yield.
 * @return {SVGElement[]} The marks.
 */
function fan(forecast, start, x, y) {
  /**
   * Draws a band or a line of this forecast.
   * @param {(year: YieldForecast) => number} high Chooses the upper end.
   * @param {(year: YieldForecast) => number} [low] Chooses the lower end.
   * @return {string} Value for the `d` attribute.
   */
  const path = (high, low) => fanPath(forecast, start, x, y, high, low);
  const last = forecast[forecast.length - 1];
  const center = y(last.yield_t_ha);
  const end = x(last.year);
  const labels = [
    // At least a line apart when the range is narrow.
    [last.high_t_ha, Math.min(y(last.high_t_ha), center - 6)],
    [last.low_t_ha, Math.max(y(last.low_t_ha), center + 6)],
  ].map(([value, position]) =>
    s(
      'text',
      {class: 'fan-limit', x: end + 5, y: position + 4},
      messages.formatNumber(value, 2),
    ),
  );
  return [
    s('path', {
      class: 'fan-outer',
      d: path(
        (year) => year.high_t_ha,
        (year) => year.low_t_ha,
      ),
    }),
    s('path', {
      class: 'fan-inner',
      d: path(
        (year) => year.inner_high_t_ha,
        (year) => year.inner_low_t_ha,
      ),
    }),
    s('path', {class: 'fan-center', d: path((year) => year.yield_t_ha)}),
    ...labels,
  ];
}

/**
 * Draws the yearly yield of a municipality.
 * @param {YearRecord[]} history One record per year; at least one has a yield.
 * @param {string} title Title.
 * @param {Metadata} metadata Years covered by the data.
 * @param {YieldForecast[]} forecast Forecast of the years after the last one.
 * @return {HTMLElement} The figure.
 */
export function historyChart(history, title, metadata, forecast) {
  const bottom = 154;
  const known = history.filter(isKnown);
  const highest = Math.max(
    ...known.map((r) => r.yield_t_ha),
    ...forecast.map((year) => year.high_t_ha),
  );
  const max = axisEnd(highest, 0.5);
  const x = yearScale(metadata, forecast.length);
  /**
   * Places a yield.
   * @param {number} value Yield.
   * @return {number} Vertical position.
   */
  const y = (value) => bottom - (value / max) * (bottom - PLOT.top);
  const latest = known.at(-1);
  const details = [
    ...known.map((r) => ({
      year: r.year,
      text: messages.CHARTS.historyDetail(r),
    })),
    ...forecast.map((f) => ({
      year: f.year,
      text: messages.FORECAST.range(f),
    })),
  ];
  const svg = s(
    'svg',
    {'viewBox': `0 0 ${WIDTH} 180`, 'role': 'img', 'aria-label': title},
    verticalAxis(max, max > 2 ? 1 : 0.5, y, 1),
    yearAxis(metadata, forecast.length, x, bottom),
    s('path', {
      class: 'series',
      d: historyPath(known, x, y, metadata.last_year_old_series),
    }),
    forecast.length && latest
      ? fan(forecast, {x: x(latest.year), y: y(latest.yield_t_ha)}, x, y)
      : [],
    known.map((r) => historyMark(x(r.year), y(r.yield_t_ha), r.flag)),
    yearAreas(details, x, bottom),
  );
  const rows = history.map(historyRow);
  for (const {year, low_t_ha: low, high_t_ha: high} of forecast) {
    const limits = messages.formatRange(low, high);
    rows.push([String(year), limits, '', messages.CHARTS.forecastFlag]);
  }
  return figure(
    title,
    svg,
    historyLegend(forecast.length > 0),
    messages.CHARTS.historyHeaders,
    rows,
  );
}

/**
 * Draws the mean rainfall of each month.
 * @param {number[]} rainfall Twelve values in millimeters.
 * @return {HTMLElement} The figure.
 */
export function rainfallChart(rainfall) {
  const bottom = 124;
  const height = bottom - PLOT.top;
  const step = Math.max(...rainfall) > 400 ? 200 : 100;
  const max = axisEnd(Math.max(...rainfall), step);
  const cell = (PLOT.right - PLOT.left) / 12;
  /**
   * Places an amount of rainfall.
   * @param {number} value Millimeters.
   * @return {number} Vertical position.
   */
  const y = (value) => bottom - (value / max) * height;
  /**
   * Places a month.
   * @param {number} month Position of the month, from 0.
   * @return {number} Horizontal position of its left side.
   */
  const left = (month) => PLOT.left + month * cell;
  const {months, rainfallTitle: title} = messages.CHARTS;
  const bars = rainfall.map((value, i) => {
    const path = barPath(left(i) + 3, y(value), cell - 6, bottom);
    return s('path', {class: 'bar', d: path});
  });
  const labels = months.map((month, i) => {
    const x = left(i + 0.5);
    const place = {x, 'y': bottom + 16, 'text-anchor': 'middle'};
    return s('text', {class: 'axis', ...place}, month[0]);
  });
  const areas = rainfall.map((value, i) => {
    const box = {x: left(i), y: PLOT.top, width: cell, height};
    const detail = `${months[i]}: ${messages.formatNumber(value)} mm`;
    return s('rect', {'class': 'hit-area', ...box, 'data-detail': detail});
  });
  const svg = s(
    'svg',
    {'viewBox': `0 0 ${WIDTH} 150`, 'role': 'img', 'aria-label': title},
    verticalAxis(max, step, y, 0),
    bars,
    labels,
    areas,
  );
  const rows = rainfall.map((value, i) => [
    months[i],
    messages.formatNumber(value),
  ]);
  return figure(title, svg, null, messages.CHARTS.rainfallHeaders, rows);
}

/**
 * Builds a bar with rounded top corners.
 * @param {number} x Left side.
 * @param {number} y Top.
 * @param {number} width Width.
 * @param {number} base Bottom.
 * @return {string} Value for the `d` attribute.
 */
function barPath(x, y, width, base) {
  const r = Math.min(4, base - y, width / 2);
  const end = x + width;
  return (
    `M${x} ${base}V${y + r}Q${x} ${y} ${x + r} ${y}H${end - r}` +
    `Q${end} ${y} ${end} ${y + r}V${base}Z`
  );
}

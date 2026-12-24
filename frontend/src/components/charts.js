/**
 * @fileoverview Small SVG charts. Each one has an equivalent table.
 */

import {CHARTS, DISCARD_REASON, formatNumber, RECORD_FLAG} from '../i18n/es.js';
import {h, s, table} from './dom.js';

const WIDTH = 340;
const PLOT = {left: 34, right: 332, top: 10};

/** Wraps a chart with its title, hover text and table. */
function figure(title, svg, legend, headers, rows) {
  const detail = h('p', {class: 'detail', 'aria-hidden': 'true'}, ' ');
  for (const area of svg.querySelectorAll('[data-detail]')) {
    area.addEventListener('pointerenter', () => {
      detail.textContent = area.dataset.detail;
    });
  }
  svg.addEventListener('pointerleave', () => {
    detail.textContent = ' ';
  });
  return h('figure', {class: 'chart'},
      h('figcaption', {}, title), svg, detail, legend,
      h('details', {}, h('summary', {}, CHARTS.showTable),
          h('div', {class: 'table-scroll'}, table(headers, rows))));
}

/** Rounds up to a comfortable end for the axis. */
function axisEnd(value, step) {
  return Math.max(step, Math.ceil(value / step) * step);
}

/** Horizontal lines and labels of the vertical axis. */
function verticalAxis(max, step, y, decimals) {
  const nodes = [];
  for (let v = 0; v <= max + 1e-9; v += step) {
    nodes.push(
        s('line', {class: 'grid', x1: PLOT.left, x2: PLOT.right, y1: y(v), y2: y(v)}),
        s('text', {class: 'axis', x: PLOT.left - 6, y: y(v) + 4, 'text-anchor': 'end'},
            formatNumber(v, decimals)));
  }
  return nodes;
}

/** Point of the history: the shape tells the data quality, not only the color. */
function historyMark(x, y, flag) {
  if (flag === 'copied') return s('circle', {class: 'hollow', cx: x, cy: y, r: 4});
  if (flag === 'adjusted') {
    return s('rect', {class: 'hollow', x: x - 4, y: y - 4, width: 8, height: 8});
  }
  return s('circle', {class: 'solid', cx: x, cy: y, r: 4});
}

/** Row of the table that goes with the history chart. */
function historyRow(record) {
  const {year, yield_t_ha: value, harvested_ha: area, flag} = record;
  return [String(year), value === null ? CHARTS.noValue : formatNumber(value, 2),
    area === null ? '' : formatNumber(area), RECORD_FLAG[flag] ?? DISCARD_REASON[flag] ?? flag];
}

/**
 * Yearly yield of a municipality.
 * @param {!Array<!Object>} history Records with year, yield_t_ha, harvested_ha and flag.
 * @param {string} title
 * @param {!Object} metadata Years covered by the data.
 * @return {!HTMLElement}
 */
export function historyChart(history, title, metadata) {
  const bottom = 154;
  const {first_year: first, last_year: last, last_year_old_series: lastOld} = metadata;
  const known = history.filter((r) => r.yield_t_ha !== null);
  const max = axisEnd(Math.max(...known.map((r) => r.yield_t_ha)), 0.5);
  const x = (year) =>
    PLOT.left + 8 + (year - first) / (last - first) * (PLOT.right - PLOT.left - 16);
  const y = (v) => bottom - v / max * (bottom - PLOT.top);
  const line = known.map((r, i) => {
    const joined = i > 0 && known[i - 1].year === r.year - 1 && r.year !== lastOld + 1;
    return `${joined ? 'L' : 'M'}${x(r.year).toFixed(1)} ${y(r.yield_t_ha).toFixed(1)}`;
  }).join('');
  const seriesBreak = (x(lastOld) + x(lastOld + 1)) / 2;
  const svg = s('svg', {viewBox: `0 0 ${WIDTH} 180`, role: 'img', 'aria-label': title},
      verticalAxis(max, max > 2 ? 1 : 0.5, y, 1),
      s('line', {class: 'break', x1: seriesBreak, x2: seriesBreak, y1: PLOT.top, y2: bottom}),
      [first, Math.floor((first + lastOld + 1) / 2), lastOld + 1, last].map((year) => s('text',
          {class: 'axis', x: x(year), y: bottom + 18, 'text-anchor': 'middle'}, String(year))),
      s('path', {class: 'series', d: line}),
      known.map((r) => historyMark(x(r.year), y(r.yield_t_ha), r.flag)),
      known.map((r) => s('rect', {
        'class': 'hit-area', 'x': x(r.year) - 8, 'y': PLOT.top, 'width': 16,
        'height': bottom - PLOT.top, 'data-detail': CHARTS.historyDetail(r),
      })));
  const legend = h('ul', {class: 'legend'}, Object.entries(RECORD_FLAG).map(([flag, text]) =>
    h('li', {}, s('svg', {viewBox: '0 0 12 12', class: 'sample', 'aria-hidden': 'true'},
        historyMark(6, 6, flag)), text)));
  return figure(title, svg, legend, CHARTS.historyHeaders, history.map(historyRow));
}

/**
 * Mean rainfall of each month.
 * @param {!Array<number>} rainfall Twelve values in millimeters.
 * @return {!HTMLElement}
 */
export function rainfallChart(rainfall) {
  const bottom = 124;
  const step = Math.max(...rainfall) > 400 ? 200 : 100;
  const max = axisEnd(Math.max(...rainfall), step);
  const y = (v) => bottom - v / max * (bottom - PLOT.top);
  const cell = (PLOT.right - PLOT.left) / 12;
  const left = (i) => PLOT.left + i * cell;
  const {months, rainfallTitle: title} = CHARTS;
  const svg = s('svg', {viewBox: `0 0 ${WIDTH} 150`, role: 'img', 'aria-label': title},
      verticalAxis(max, step, y, 0),
      rainfall.map((v, i) => s('path', {
        class: 'bar', d: barPath(left(i) + 3, y(v), cell - 6, bottom)})),
      months.map((m, i) => s('text', {class: 'axis', x: left(i + 0.5), y: bottom + 16,
        'text-anchor': 'middle'}, m[0].toUpperCase())),
      rainfall.map((v, i) => s('rect', {'class': 'hit-area', 'x': left(i), 'y': PLOT.top,
        'width': cell, 'height': bottom - PLOT.top,
        'data-detail': `${months[i]}: ${formatNumber(v)} mm`})));
  return figure(title, svg, null, CHARTS.rainfallHeaders,
      rainfall.map((v, i) => [months[i], formatNumber(v)]));
}

/** Bar with rounded top corners. */
function barPath(x, y, width, base) {
  const r = Math.min(4, base - y, width / 2);
  return `M${x} ${base}V${y + r}Q${x} ${y} ${x + r} ${y}H${x + width - r}` +
      `Q${x + width} ${y} ${x + width} ${y + r}V${base}Z`;
}

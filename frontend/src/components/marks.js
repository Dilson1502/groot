/**
 * @fileoverview Draw small marks: icons, level of a zone, accuracy and bars.
 * They always go next to a text that says the same.
 */

import {computePercentage, TIMES} from '../services/summaries.js';
import {h, s} from './dom.js';

/** @import {HarvestCases, YieldClass} from '../types.js' */

/** Draw each icon with these lines, on a grid of 24 by 24. */
const ICONS = {
  pin: 'M12 2a7 7 0 0 1 7 7c0 5-7 13-7 13S5 14 5 9a7 7 0 0 1 7-7ZM12 6.5a2.5 2.5 0 1 0 0 5a2.5 2.5 0 1 0 0-5Z',
  lines: 'M2 17l6-7 5 4 9-9M2 9l6 6 5-2 9 5',
  search: 'M10 3a7 7 0 1 0 0 14a7 7 0 1 0 0-14ZM15 15l6 6',
  edit: 'M4 20l1-5L16 4l4 4L9 19Z',
  calculator:
    'M7 2h10a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2ZM8.5 7h7M8 12h2M14 12h2M8 17h2M14 17h2',
  close: 'M5 5l14 14M19 5L5 19',
  back: 'M15 5l-7 7 7 7',
  down: 'M5 9l7 7 7-7',
  visit:
    'M12 5a3.5 3.5 0 1 0 0 7a3.5 3.5 0 1 0 0-7ZM5 21c.6-5 3.5-7 7-7s6.4 2 7 7M6 7h12M8.5 6.5c.5-4 6.5-4 7 0',
  soil: 'M9 3h6M10 3v7L5 19c-.5 1 0 2 1 2h12c1 0 1.5-1 1-2L14 10V3M7.5 15h9',
  legal: 'M5 2h10l4 4v16H5ZM15 2v4h4M8.5 14l2.5 2.5 4.5-5',
};

/** List the classes of a zone, from the lowest to the highest. */
const LEVELS = ['low', 'medium', 'high'];

/**
 * Draw an icon.
 * @param {keyof typeof ICONS} name Name of the icon.
 * @return {SVGElement} The icon.
 */
export function drawIcon(name) {
  const box = {'viewBox': '0 0 24 24', 'class': 'icon', 'aria-hidden': true};
  return s('svg', box, s('path', {d: ICONS[name]}));
}

/**
 * Draw a level as up to three bars.
 * @param {YieldClass|null} level Class of a zone, or null without one.
 * @return {HTMLElement} The bars.
 */
export function drawLevelBars(level) {
  const height = level ? LEVELS.indexOf(level) : -1;
  const bars = LEVELS.map((_, i) =>
    h('span', {class: i <= height ? 'full' : null}),
  );
  return h('span', {'class': 'level-bars', 'aria-hidden': 'true'}, bars);
}

/**
 * Draw ten dots, as many full as times the forecast was right.
 * @param {number} times Times out of ten.
 * @return {HTMLElement} The dots.
 */
export function drawTenDots(times) {
  const dots = Array.from({length: TIMES}, (_, i) =>
    h('span', {class: i < times ? 'full' : null}),
  );
  return h('span', {'class': 'dots', 'aria-hidden': 'true'}, dots);
}

/**
 * Draw a percentage as a bar.
 * @param {number} percentage Percentage.
 * @param {string} [style] Extra class.
 * @return {HTMLElement} The bar.
 */
export function drawShareBar(percentage, style = '') {
  const fill = h('span', {class: 'fill', style: `width:${percentage}%`});
  const track = {'class': `track ${style}`, 'aria-hidden': 'true'};
  return h('span', track, fill);
}

/**
 * Draw the profit from the low harvest to the high one, with a mark at zero and
 * another at the central case. What is lost has stripes.
 * @param {HarvestCases} profit Profit of each case.
 * @return {HTMLElement} The bar.
 */
export function drawProfitBar({low, center, high}) {
  // Leave zero always inside, to show which part is a loss.
  const start = Math.min(low, 0);
  const length = Math.max(high, 0) - start || 1;
  /**
   * Find the place of an amount.
   * @param {number} value Money.
   * @return {number} Percentage of the width.
   */
  const place = (value) => computePercentage(value - start, length);
  /**
   * Draw a part of the bar, if it has any length.
   * @param {string} style Class.
   * @param {number} from Where it starts, in money.
   * @param {number} to Where it ends, in money.
   * @return {HTMLElement|null} The part.
   */
  const drawPart = (style, from, to) => {
    if (to <= from) return null;
    const width = place(to) - place(from);
    return h('span', {
      class: style,
      style: `left:${place(from)}%;width:${width}%`,
    });
  };
  return h(
    'div',
    {'class': 'profit-bar', 'aria-hidden': 'true'},
    drawPart('lost', low, Math.min(high, 0)),
    drawPart('earned', Math.max(low, 0), high),
    h('span', {class: 'zero', style: `left:${place(0)}%`}),
    h('span', {class: 'middle', style: `left:${place(center)}%`}),
  );
}

/**
 * Draw some mountains.
 * @return {SVGElement} The drawing.
 */
export function drawRidge() {
  const box = {
    'viewBox': '0 0 120 24',
    'class': 'ridge',
    'preserveAspectRatio': 'none',
    'aria-hidden': true,
  };
  return s('svg', box, s('path', {d: 'M0 24L34 6L54 16L84 1L120 24Z'}));
}

/**
 * Draw the amounts of the months as small bars.
 * @param {number[]} values Amounts.
 * @return {HTMLElement} The bars.
 */
export function drawMonthBars(values) {
  const highest = Math.max(...values, 1);
  const bars = values.map((value) =>
    h('span', {style: `height:${computePercentage(value, highest)}%`}),
  );
  return h('span', {'class': 'month-bars', 'aria-hidden': 'true'}, bars);
}

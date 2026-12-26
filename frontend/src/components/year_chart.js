/**
 * @fileoverview Frame that the charts of yields share: axes, chosen year and
 * the buttons of the predicted years. It redraws itself to fit its width.
 */

import {messages} from '../i18n/index.js';
import {createScale, labeledYears, nearestYear} from './chart_scale.js';
import {h, s} from './dom.js';

/** @import {Metadata} from '../types.js' */
/** @import {Scale} from './chart_scale.js' */

/**
 * Draws the marks of a chart for the year on view.
 * @typedef {(scale: Scale, year: number) => SVGElement[]} Painter
 */

/**
 * @typedef {object} YearChartOptions
 * @property {Metadata} metadata Years covered by the data.
 * @property {number} ahead Predicted years.
 * @property {number} highest Highest value to show.
 * @property {string} label Description for those who do not see the chart.
 * @property {Painter} paint Draws the marks.
 * @property {(year: number) => void} onYear Receives the year that is pointed
 *     at.
 * @property {() => void} onLeave Called when the mouse leaves the chart.
 */

/** Width from which the charts are taller, in pixels. */
const WIDE = 560;

/** Chart of yields by year. */
export class YearChart {
  /**
   * Creates the chart. It is drawn when it is on the page.
   * @param {YearChartOptions} options Data and events.
   * @param {number} year Year on view at the start.
   */
  constructor(options, year) {
    this.options_ = options;
    this.year_ = year;
    /** @type {Scale|null} */
    this.scale_ = null;
    this.svg_ = s('svg', {'role': 'img', 'aria-label': options.label});
    this.node = h('div', {class: 'year-chart'}, this.svg_);
    /**
     * Reports the year under the pointer.
     * @param {Event} event Movement or touch.
     * @return {void}
     */
    const report = (event) => {
      if (!this.scale_) return;
      const {left} = this.node.getBoundingClientRect();
      const {clientX} = /** @type {PointerEvent} */ (event);
      options.onYear(nearestYear(this.scale_, clientX - left));
    };
    this.node.addEventListener('pointermove', report);
    this.node.addEventListener('click', report);
    this.node.addEventListener('pointerleave', (event) => {
      // After a touch, the year stays on view.
      if (event.pointerType === 'mouse') options.onLeave();
    });
    new ResizeObserver(() => this.draw_()).observe(this.node);
  }

  /**
   * Changes the year on view.
   * @param {number} year Year.
   * @return {void}
   */
  show(year) {
    this.year_ = year;
    this.draw_();
  }

  /**
   * Draws everything with the current width.
   * @return {void}
   * @private
   */
  draw_() {
    const width = this.node.clientWidth;
    if (!width) return;
    const {metadata, ahead, highest, paint} = this.options_;
    const height = width < WIDE ? 230 : 300;
    const scale = createScale({width, height}, metadata, ahead, highest);
    this.scale_ = scale;
    this.svg_.setAttribute('viewBox', `0 0 ${width} ${height}`);
    this.svg_.setAttribute('height', String(height));
    this.svg_.replaceChildren(
      ...yieldAxis(scale),
      ...yearAxis(scale, metadata, ahead, this.year_),
      ...paint(scale, this.year_),
    );
  }
}

/**
 * Draws the horizontal lines and their values.
 * @param {Scale} scale Scale of the chart.
 * @return {SVGElement[]} Lines and labels.
 */
function yieldAxis({left, right, yields, decimals, y}) {
  return yields.flatMap((value) => {
    const height = y(value);
    const label = {'x': left - 6, 'y': height + 4, 'text-anchor': 'end'};
    const text = messages.formatNumber(value, decimals);
    return [
      s('line', {class: 'grid', x1: left, x2: right, y1: height, y2: height}),
      s('text', {class: 'axis', ...label}, text),
    ];
  });
}

/**
 * Draws the years, the line where the series breaks and the year on view.
 * @param {Scale} scale Scale of the chart.
 * @param {Metadata} metadata Years covered by the data.
 * @param {number} ahead Predicted years.
 * @param {number} chosen Year on view.
 * @return {SVGElement[]} Lines and labels.
 */
function yearAxis(scale, metadata, ahead, chosen) {
  const {top, bottom, x} = scale;
  const lastOld = metadata.last_year_old_series;
  const middle = (x(lastOld) + x(lastOld + 1)) / 2;
  const labels = labeledYears(metadata, ahead).map((year) => {
    const place = {'x': x(year), 'y': bottom + 18, 'text-anchor': 'middle'};
    // Four digits do not fit when there are many predicted years.
    const isShort = ahead > 2 && year > metadata.last_year;
    const text = isShort ? `’${String(year).slice(2)}` : String(year);
    const style = year === chosen ? 'axis axis-chosen' : 'axis';
    return s('text', {class: style, ...place}, text);
  });
  return [
    s('line', {class: 'break', x1: middle, x2: middle, y1: top, y2: bottom}),
    s('line', {
      class: 'cursor',
      x1: x(chosen),
      x2: x(chosen),
      y1: top,
      y2: bottom,
    }),
    ...labels,
  ];
}

/**
 * Creates the buttons of the predicted years.
 * @param {number[]} years Predicted years.
 * @param {(year: number) => void} onPick Receives the chosen year.
 * @return {{node: HTMLElement, show: (year: number) => void}} The buttons, and
 *     how to mark the year on view.
 */
export function yearButtons(years, onPick) {
  const buttons = years.map((year) => {
    const attributes = {type: 'button', class: 'chip'};
    const onclick = () => onPick(year);
    return h('button', {...attributes, onclick}, String(year));
  });
  const label = {'role': 'group', 'aria-label': messages.FORECAST.years};
  return {
    node: h('div', {class: 'chips', ...label}, buttons),
    show: (year) => {
      buttons.forEach((button, i) => {
        button.setAttribute('aria-pressed', String(years[i] === year));
      });
    },
  };
}

/**
 * Creates the state of the year on view, which a chart, its buttons and its
 * figures share.
 * @param {number} start Year on view at the start.
 * @param {number} last Last year with data.
 * @param {(year: number) => void} draw Shows a year.
 * @return {{point: (year: number) => void, leave: () => void}} What to do when
 *     a year is pointed at and when the pointer leaves. A predicted year stays
 *     on view; an earlier one, only meanwhile.
 */
export function yearState(start, last, draw) {
  let chosen = start;
  let shown = start;
  /**
   * Shows a year, only if it changes.
   * @param {number} year Year.
   * @return {void}
   */
  const show = (year) => {
    if (year === shown) return;
    shown = year;
    draw(year);
  };
  return {
    point: (year) => {
      if (year > last) chosen = year;
      show(year);
    },
    leave: () => show(chosen),
  };
}

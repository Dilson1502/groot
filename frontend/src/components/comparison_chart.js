/**
 * @fileoverview History and forecast of the compared municipalities, one over
 * the other.
 */

import {fanPath, historyPath, isKnown} from './chart_scale.js';
import {s} from './dom.js';

/** @import {Assessment, Metadata} from '../types.js' */
/** @import {Painter} from './year_chart.js' */

/** Shapes around the origin, so that color is not the only difference. */
const SHAPES = [
  'M-5 0a5 5 0 1 0 10 0a5 5 0 1 0 -10 0Z',
  'M-5 -5H5V5H-5Z',
  'M0 -6L6 5H-6Z',
  'M0 -6.5L6.5 0L0 6.5L-6.5 0Z',
];

/**
 * Draws the mark of a municipality.
 * @param {number} slot Color and shape.
 * @param {number} x Horizontal position.
 * @param {number} y Vertical position.
 * @return {SVGElement} The mark.
 */
function mark(slot, x, y) {
  return s('path', {
    class: `slot-mark slot-${slot}`,
    d: SHAPES[slot],
    transform: `translate(${x} ${y})`,
  });
}

/**
 * Draws the mark of a municipality next to its name.
 * @param {number} slot Color and shape.
 * @return {SVGElement} A small drawing.
 */
export function slotSample(slot) {
  const box = {'viewBox': '0 0 16 16', 'class': 'sample', 'aria-hidden': true};
  return s('svg', box, mark(slot, 8, 8));
}

/**
 * Prepares the drawing of several municipalities.
 * @param {Array<{slot: number, assessment: Assessment}>} entries Colors and
 *     data.
 * @param {Metadata} metadata Years covered by the data.
 * @return {Painter} Draws the marks.
 */
export function comparisonPainter(entries, metadata) {
  return (scale) => {
    const bands = [];
    const lines = [];
    for (const {slot, assessment} of entries) {
      const {crop_record: record, forecast} = assessment;
      const known = record?.history.filter(isKnown) ?? [];
      const latest = known.at(-1);
      if (!latest) continue;
      const history = historyPath(known, scale, metadata.last_year_old_series);
      lines.push(s('path', {class: `slot-line slot-${slot}`, d: history}));
      if (forecast.length) {
        const band = fanPath(
          forecast,
          latest,
          scale,
          (year) => year.high_t_ha,
          (year) => year.low_t_ha,
        );
        const center = fanPath(
          forecast,
          latest,
          scale,
          (year) => year.yield_t_ha,
        );
        bands.push(s('path', {class: `slot-band slot-${slot}`, d: band}));
        lines.push(
          s('path', {class: `slot-line slot-center slot-${slot}`, d: center}),
        );
      }
      const {year, yield_t_ha: value} = latest;
      lines.push(mark(slot, scale.x(year), scale.y(value)));
    }
    // The bands go behind the lines of every municipality.
    return [...bands, ...lines];
  };
}

/**
 * @fileoverview Draw the history and forecast of the compared municipalities,
 * one over
 * the other.
 */

import {buildFanPath, buildHistoryPath, isKnown} from './chart_scale.js';
import {s} from './dom.js';

/** @import {Assessment, Metadata} from '../types.js' */
/** @import {Painter} from './year_chart.js' */

/** Draw shapes around the origin, so that color is not the only difference. */
const SHAPES = [
  'M-5 0a5 5 0 1 0 10 0a5 5 0 1 0 -10 0Z',
  'M-5 -5H5V5H-5Z',
  'M0 -6L6 5H-6Z',
  'M0 -6.5L6.5 0L0 6.5L-6.5 0Z',
];

/** Draw the sample in a square with this side. */
const SAMPLE_SIZE = 16;

/**
 * Draw the mark of a municipality.
 * @param {number} slot Color and shape.
 * @param {number} x Horizontal position.
 * @param {number} y Vertical position.
 * @return {SVGElement} The mark.
 */
function drawMark(slot, x, y) {
  return s('path', {
    class: `slot-mark slot-${slot}`,
    d: SHAPES[slot],
    transform: `translate(${x} ${y})`,
  });
}

/**
 * Draw the mark of a municipality next to its name.
 * @param {number} slot Color and shape.
 * @return {SVGElement} A small drawing.
 */
export function drawSlotSample(slot) {
  const box = {
    'viewBox': `0 0 ${SAMPLE_SIZE} ${SAMPLE_SIZE}`,
    'class': 'sample',
    'aria-hidden': true,
  };
  return s('svg', box, drawMark(slot, SAMPLE_SIZE / 2, SAMPLE_SIZE / 2));
}

/**
 * Prepare the drawing of several municipalities.
 * @param {Array<{slot: number, assessment: Assessment}>} entries Colors and
 *     data.
 * @param {Metadata} metadata Years covered by the data.
 * @return {Painter} Draws the marks.
 */
export function createComparisonPainter(entries, metadata) {
  return (scale) => {
    const bands = [];
    const lines = [];
    for (const {slot, assessment} of entries) {
      const {crop_record: record, forecast} = assessment;
      const known = record?.history.filter(isKnown) ?? [];
      const latest = known.at(-1);
      if (!latest) continue;
      const history = buildHistoryPath(
        known,
        scale,
        metadata.last_year_old_series,
      );
      lines.push(s('path', {class: `slot-line slot-${slot}`, d: history}));
      if (forecast.length) {
        const band = buildFanPath(
          forecast,
          latest,
          scale,
          (year) => year.high_t_ha,
          (year) => year.low_t_ha,
        );
        const center = buildFanPath(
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
      lines.push(drawMark(slot, scale.x(year), scale.y(value)));
    }
    // Put the bands behind the lines of every municipality.
    return [...bands, ...lines];
  };
}

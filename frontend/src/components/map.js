/**
 * @fileoverview Draw a small map that shows where the chosen place is. It is
 * not a
 * control: the municipality is chosen in the list.
 */

import {s} from './dom.js';

/** @import {Point} from '../types.js' */

const WIDTH = 340;
const PIN_RADIUS = 8;
const BOUNDS = {west: -79.3, east: -66.6, south: -4.4, north: 12.7};
/**
 * Use one scale for both axes: this close to the equator, a degree of longitude
 * is almost as long as one of latitude.
 */
const SCALE = WIDTH / (BOUNDS.east - BOUNDS.west);
const HEIGHT = Math.round((BOUNDS.north - BOUNDS.south) * SCALE);

/**
 * Draw the country and, if there is one, the chosen place.
 * @param {number[][][]} outline Rings of [lon, lat] points.
 * @param {Point|null} site Place to mark.
 * @param {string} label Description of the map.
 * @return {SVGElement} The map.
 */
export function drawLocatorMap(outline, site, label) {
  const [cx, cy] = site ? project(site.lon, site.lat) : [0, 0];
  const box = {viewBox: `0 0 ${WIDTH} ${HEIGHT}`, role: 'img'};
  return s(
    'svg',
    {...box, 'aria-label': label},
    s('path', {class: 'country', d: buildOutlinePath(outline)}),
    site ? s('circle', {class: 'pin', cx, cy, r: PIN_RADIUS}) : null,
  );
}

/**
 * Turn coordinates into SVG units.
 * @param {number} lon Longitude.
 * @param {number} lat Latitude.
 * @return {number[]} Horizontal and vertical position.
 */
function project(lon, lat) {
  const position = [(lon - BOUNDS.west) * SCALE, (BOUNDS.north - lat) * SCALE];
  return position.map((v) => Number(v.toFixed(1)));
}

/**
 * Join the rings in a single path.
 * @param {number[][][]} rings Rings of [lon, lat] points.
 * @return {string} Value for the `d` attribute.
 */
function buildOutlinePath(rings) {
  return rings
    .map((ring) => {
      const points = ring.map(([lon, lat]) => project(lon, lat).join(' '));
      return `M${points.join('L')}Z`;
    })
    .join('');
}

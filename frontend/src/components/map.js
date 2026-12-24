/**
 * @fileoverview SVG map of Colombia: outline, municipalities with the crop and
 * chosen site.
 */

import {s} from './dom.js';

/** @import {Point} from '../types.js' */

const WIDTH = 360;
const BOUNDS = {west: -79.3, east: -66.6, south: -4.4, north: 12.7};
/**
 * This close to the equator, a degree of longitude is almost as long as one of
 * latitude.
 */
const SCALE = WIDTH / (BOUNDS.east - BOUNDS.west);
const HEIGHT = Math.round((BOUNDS.north - BOUNDS.south) * SCALE);

/** Draws the map and reports the point that is touched. */
export class CountryMap {
  /**
   * Draws the outline and listens to the clicks.
   * @param {Element} svg Element that holds the map.
   * @param {number[][][]} outline Rings of [lon, lat] points.
   * @param {(point: Point) => void} onSelect Receives the touched point.
   */
  constructor(svg, outline, onSelect) {
    this.svg_ = svg;
    this.dots_ = s('g', {class: 'dots'});
    this.marker_ = s('g', {class: 'marker'});
    svg.setAttribute('viewBox', `0 0 ${WIDTH} ${HEIGHT}`);
    svg.append(
      s('path', {class: 'country', d: outlinePath(outline)}),
      this.dots_,
      this.marker_,
    );
    svg.addEventListener('click', (event) => {
      onSelect(this.toCoordinates_(/** @type {MouseEvent} */ (event)));
    });
  }

  /**
   * Draws one dot per municipality.
   * @param {Point[]} municipalities Points to draw.
   * @return {void}
   */
  showMunicipalities(municipalities) {
    const dots = municipalities.map((m) => {
      const [x, y] = project(m.lon, m.lat);
      return s('circle', {cx: x, cy: y, r: 1.6});
    });
    this.dots_.replaceChildren(...dots);
  }

  /**
   * Marks the chosen site.
   * @param {Point} site Point to mark.
   * @return {void}
   */
  mark(site) {
    const [x, y] = project(site.lon, site.lat);
    this.marker_.replaceChildren(
      s('circle', {cx: x, cy: y, r: 7}),
      s('circle', {cx: x, cy: y, r: 2.5, class: 'center'}),
    );
  }

  /**
   * Finds the coordinates of a click.
   * @param {MouseEvent} event Click on the map.
   * @return {Point} Its coordinates, with three decimals.
   * @private
   */
  toCoordinates_(event) {
    const box = this.svg_.getBoundingClientRect();
    const scale = Math.min(box.width / WIDTH, box.height / HEIGHT);
    const marginX = (box.width - WIDTH * scale) / 2;
    const marginY = (box.height - HEIGHT * scale) / 2;
    const x = (event.clientX - box.left - marginX) / scale;
    const y = (event.clientY - box.top - marginY) / scale;
    return {
      lat: Number((BOUNDS.north - y / SCALE).toFixed(3)),
      lon: Number((x / SCALE + BOUNDS.west).toFixed(3)),
    };
  }
}

/**
 * Turns coordinates into SVG units.
 * @param {number} lon Longitude.
 * @param {number} lat Latitude.
 * @return {number[]} Horizontal and vertical position.
 */
function project(lon, lat) {
  const position = [(lon - BOUNDS.west) * SCALE, (BOUNDS.north - lat) * SCALE];
  return position.map((v) => Number(v.toFixed(1)));
}

/**
 * Joins the rings in a single path.
 * @param {number[][][]} rings Rings of [lon, lat] points.
 * @return {string} Value for the `d` attribute.
 */
function outlinePath(rings) {
  return rings
    .map((ring) => {
      const points = ring.map(([lon, lat]) => project(lon, lat).join(' '));
      return `M${points.join('L')}Z`;
    })
    .join('');
}

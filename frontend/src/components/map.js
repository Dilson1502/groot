/**
 * @fileoverview SVG map of Colombia: outline, municipalities with the crop and chosen site.
 */

import {s} from './dom.js';

const WIDTH = 360;
const BOUNDS = {west: -79.3, east: -66.6, south: -4.4, north: 12.7};
/** This close to the equator, a degree of longitude is almost as long as one of latitude. */
const SCALE = WIDTH / (BOUNDS.east - BOUNDS.west);
const HEIGHT = Math.round((BOUNDS.north - BOUNDS.south) * SCALE);

/** Draws the map and reports the point that is touched. */
export class CountryMap {
  /**
   * @param {!SVGElement} svg
   * @param {!Array<!Array<!Array<number>>>} outline
   * @param {function({lat: number, lon: number})} onSelect
   */
  constructor(svg, outline, onSelect) {
    this.svg_ = svg;
    this.dots_ = s('g', {class: 'dots'});
    this.marker_ = s('g', {class: 'marker'});
    svg.setAttribute('viewBox', `0 0 ${WIDTH} ${HEIGHT}`);
    svg.append(s('path', {class: 'country', d: outlinePath(outline)}), this.dots_, this.marker_);
    svg.addEventListener('click', (event) => onSelect(this.toCoordinates_(event)));
  }

  /** @param {!Array<{lat: number, lon: number}>} municipalities */
  showMunicipalities(municipalities) {
    this.dots_.replaceChildren(...municipalities.map((m) => {
      const [x, y] = project(m.lon, m.lat);
      return s('circle', {cx: x, cy: y, r: 1.6});
    }));
  }

  /** @param {{lat: number, lon: number}} site */
  mark(site) {
    const [x, y] = project(site.lon, site.lat);
    this.marker_.replaceChildren(s('circle', {cx: x, cy: y, r: 7}),
        s('circle', {cx: x, cy: y, r: 2.5, class: 'center'}));
  }

  /** @private */
  toCoordinates_(event) {
    const box = this.svg_.getBoundingClientRect();
    const scale = Math.min(box.width / WIDTH, box.height / HEIGHT);
    const x = (event.clientX - box.left - (box.width - WIDTH * scale) / 2) / scale;
    const y = (event.clientY - box.top - (box.height - HEIGHT * scale) / 2) / scale;
    return {
      lat: Number((BOUNDS.north - y / SCALE).toFixed(3)),
      lon: Number((x / SCALE + BOUNDS.west).toFixed(3)),
    };
  }
}

/** Turns longitude and latitude into SVG units. */
function project(lon, lat) {
  return [(lon - BOUNDS.west) * SCALE, (BOUNDS.north - lat) * SCALE]
      .map((v) => Number(v.toFixed(1)));
}

/** Joins the rings in a single path. */
function outlinePath(rings) {
  return rings.map((ring) =>
    'M' + ring.map(([lon, lat]) => project(lon, lat).join(' ')).join('L') + 'Z').join('');
}

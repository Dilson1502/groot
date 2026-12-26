/**
 * @fileoverview Fields that choose a site: the lists of departments and
 * municipalities, and the exact location, which is optional.
 */

import {placeName, titleCase} from '../i18n/format.js';
import {messages} from '../i18n/index.js';
import {
  MAX_ELEVATION_M,
  parseCoordinates,
  parseElevation,
} from '../services/coordinates.js';
import {groupByDepartment} from '../services/municipality_list.js';
import {byId, h, inputById, selectById} from './dom.js';

/** @import {Message, Municipality, Point, Site} from '../types.js' */

/**
 * @typedef {object} FormProblem
 * @property {Message} message What is wrong.
 * @property {HTMLElement} field Field to correct.
 */

/**
 * Writes a point as the person would type it.
 * @param {Point} point Point.
 * @return {string} Latitude and longitude.
 */
function pointText({lat, lon}) {
  return `${lat}, ${lon}`;
}

/**
 * Chooses a site. A municipality fills in the exact location with its seat, and
 * the person can change it. The last choice replaces the earlier ones.
 */
export class LocationForm {
  /**
   * Fills in the departments and connects the events.
   * @param {Municipality[]} municipalities Every municipality.
   */
  constructor(municipalities) {
    this.groups_ = groupByDepartment(municipalities);
    this.departmentSelect_ = selectById('department');
    this.municipalitySelect_ = selectById('municipality');
    this.coordinatesInput_ = inputById('coordinates');
    this.elevationInput_ = inputById('elevation');
    const departments = [...this.groups_.keys()].map((name) =>
      h('option', {value: name}, titleCase(name)),
    );
    this.departmentSelect_.append(...departments);
    this.departmentSelect_.addEventListener('change', () => {
      this.listMunicipalities_();
      this.fillDefaults_();
    });
    this.municipalitySelect_.addEventListener('change', () => {
      this.fillDefaults_();
    });
    this.coordinatesInput_.addEventListener('input', () => {
      // The elevation of the seat is not the one of another point.
      if (this.hasDefaultElevation_) this.elevationInput_.value = '';
      this.draw();
    });
    this.elevationInput_.addEventListener('input', () => {
      this.draw();
    });
  }

  /**
   * Finds the chosen municipality.
   * @return {Municipality|null} Null when there is none.
   * @private
   */
  get municipality_() {
    const options = this.groups_.get(this.departmentSelect_.value) ?? [];
    const code = this.municipalitySelect_.value;
    return options.find((m) => m.code === code) ?? null;
  }

  /**
   * Tells whether the coordinates are the ones of the chosen municipality.
   * @return {boolean} False when the person wrote others.
   * @private
   */
  get hasDefaultPoint_() {
    const municipality = this.municipality_;
    const text = this.coordinatesInput_.value.trim();
    return municipality !== null && text === pointText(municipality);
  }

  /**
   * Tells whether the elevation is the one of the chosen municipality.
   * @return {boolean} False when the person wrote another or it is not known.
   * @private
   */
  get hasDefaultElevation_() {
    const elevation = this.municipality_?.elevation_m ?? null;
    const text = this.elevationInput_.value.trim();
    return elevation !== null && text === String(elevation);
  }

  /**
   * Tells where the default location comes from, in the current language.
   * @return {void}
   */
  draw() {
    const municipality = this.municipality_;
    byId('default-location').textContent =
      municipality && this.hasDefaultPoint_
        ? messages.FORM.defaultLocation(municipality, this.hasDefaultElevation_)
        : '';
  }

  /**
   * Chooses a point of the map instead of a municipality.
   * @param {Point} point Touched point.
   * @return {void}
   */
  setPoint(point) {
    if (this.hasDefaultElevation_) this.elevationInput_.value = '';
    this.departmentSelect_.value = '';
    this.listMunicipalities_();
    this.coordinatesInput_.value = pointText(point);
    this.draw();
  }

  /**
   * Reads the chosen site.
   * @return {Site|FormProblem} The site, or what is wrong with the form.
   */
  read() {
    const elevationText = this.elevationInput_.value.trim();
    const elevation = elevationText ? parseElevation(elevationText) : null;
    if (Number.isNaN(elevation)) {
      return {
        message: () => messages.FORM.invalidElevation(MAX_ELEVATION_M),
        field: this.elevationInput_,
      };
    }
    const municipality = this.municipality_;
    const text = this.coordinatesInput_.value.trim();
    if (municipality && (!text || this.hasDefaultPoint_)) {
      return {
        lat: municipality.lat,
        lon: municipality.lon,
        // The page must not present the elevation of the seat as the plot's.
        elevation: this.hasDefaultElevation_ ? null : elevation,
        name: placeName(municipality),
      };
    }
    if (!text) {
      const {value: department} = this.departmentSelect_;
      return {
        message: () => messages.FORM.emptySite,
        field: department ? this.municipalitySelect_ : this.departmentSelect_,
      };
    }
    const point = parseCoordinates(text);
    if (!point) {
      return {
        message: () => messages.FORM.invalidCoordinates,
        field: this.coordinatesInput_,
      };
    }
    return {...point, elevation, name: pointText(point)};
  }

  /**
   * Marks the field to correct.
   * @param {HTMLElement|null} field Field, or null when everything is right.
   * @return {void}
   */
  markInvalid(field) {
    const fields = [
      this.departmentSelect_,
      this.municipalitySelect_,
      this.coordinatesInput_,
      this.elevationInput_,
    ];
    for (const node of fields) {
      node.setAttribute('aria-invalid', String(node === field));
    }
  }

  /**
   * Lists the municipalities of the chosen department.
   * @return {void}
   * @private
   */
  listMunicipalities_() {
    const municipalities = this.groups_.get(this.departmentSelect_.value) ?? [];
    const [placeholder] = this.municipalitySelect_.options;
    const options = municipalities.map((m) =>
      h('option', {value: m.code}, titleCase(m.name)),
    );
    this.municipalitySelect_.replaceChildren(placeholder, ...options);
    this.municipalitySelect_.value = '';
    this.municipalitySelect_.disabled = !municipalities.length;
  }

  /**
   * Fills in the location of the seat, or clears it without a municipality.
   * @return {void}
   * @private
   */
  fillDefaults_() {
    const municipality = this.municipality_;
    this.coordinatesInput_.value = municipality ? pointText(municipality) : '';
    this.elevationInput_.value = String(municipality?.elevation_m ?? '');
    this.draw();
  }
}

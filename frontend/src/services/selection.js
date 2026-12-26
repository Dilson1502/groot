/**
 * @fileoverview What the person chose: crop, municipality and, if they want,
 * the point of their plot. The municipality rules: a point never changes it. No
 * DOM access.
 */

/** @import {Crop, Municipality, Point, Site} from '../types.js' */

/** Keeps the choices of the person. */
export class Selection {
  /** Starts without a municipality. */
  constructor() {
    /** @type {Crop} */
    this.crop = 'coffee';
    /** @type {string|null} */
    this.department = null;
    /** @type {Municipality|null} */
    this.municipality = null;
    /** @type {{point: Point, elevation: number|null}|null} */
    this.plot_ = null;
  }

  /**
   * Chooses a municipality. The point of another one is forgotten.
   * @param {Municipality} municipality Chosen municipality.
   * @return {void}
   */
  choose(municipality) {
    this.municipality = municipality;
    this.department = municipality.department;
    this.plot_ = null;
  }

  /**
   * Uses the point of a plot instead of the seat.
   * @param {Point} point Coordinates of the plot.
   * @param {number|null} elevation Its elevation, or null when it is unknown.
   * @return {void}
   */
  usePlot({lat, lon}, elevation) {
    this.plot_ = {point: {lat, lon}, elevation};
  }

  /**
   * Goes back to the seat of the municipality.
   * @return {void}
   */
  useSeat() {
    this.plot_ = null;
  }

  /**
   * Tells whether the municipality has records of the crop.
   * @return {boolean} False too when there is no municipality.
   */
  get hasCrop() {
    return this.municipality?.crops.includes(this.crop) ?? false;
  }

  /**
   * Gives the place in use: the plot or, without it, the seat.
   * @return {Site|null} The place, or null when there is no municipality.
   */
  get site() {
    if (!this.municipality) return null;
    if (this.plot_) {
      const {point, elevation} = this.plot_;
      return {...point, elevation, isPlot: true};
    }
    const {lat, lon, elevation_m: elevation} = this.municipality;
    return {lat, lon, elevation, isPlot: false};
  }
}

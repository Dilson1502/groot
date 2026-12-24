/**
 * @fileoverview Reads what the person types: coordinates and elevation. No DOM
 * access.
 */

/** @import {Point} from '../types.js' */

/** Highest point of the country, rounded up, in meters. */
export const MAX_ELEVATION_M = 5800;

const NUMBER = '[+-]?\\d{1,3}(?:[.,]\\d+)?';
const COORDINATES = new RegExp(
  `^\\s*(${NUMBER})\\s*°?\\s*(?:[,;]\\s*|\\s+)(${NUMBER})\\s*°?\\s*$`,
);

/**
 * Reads "latitude, longitude". Accepts a decimal point or comma.
 * @param {string} text What the person typed.
 * @return {Point|null} Null when the text is not two numbers.
 */
export function parseCoordinates(text) {
  const found = text.match(COORDINATES);
  if (!found) return null;
  const [lat, lon] = found.slice(1).map((v) => Number(v.replace(',', '.')));
  return {lat, lon};
}

/**
 * Reads an elevation. "1,500", "1.500" and "1500" are the same: no elevation
 * needs three decimals, so the symbol separates thousands.
 * @param {string} text What the person typed.
 * @return {number} Meters, or NaN when it is not a possible elevation.
 */
export function parseElevation(text) {
  const digits = text
    .trim()
    .replace(/\s*m$/i, '')
    .replace(/[.,\s](?=\d{3}$)/, '');
  const value = Number(digits);
  return value >= 0 && value <= MAX_ELEVATION_M ? value : NaN;
}

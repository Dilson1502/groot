/**
 * @fileoverview Reads what the person types: coordinates and elevation. No DOM access.
 */

/** @const {number} Highest point of the country, rounded up, in meters. */
export const MAX_ELEVATION_M = 5800;

/**
 * Reads "latitude, longitude". Accepts a decimal point or comma.
 * @param {string} text
 * @return {?{lat: number, lon: number}} Null when the text is not two numbers.
 */
export function parseCoordinates(text) {
  const number = '[+-]?\\d{1,3}(?:[.,]\\d+)?';
  const pattern = new RegExp(
      `^\\s*(${number})\\s*°?\\s*(?:[,;]\\s*|\\s+)(${number})\\s*°?\\s*$`);
  const found = text.match(pattern);
  if (!found) return null;
  const [lat, lon] = found.slice(1).map((v) => Number(v.replace(',', '.')));
  return {lat, lon};
}

/**
 * Reads an elevation. "1.500" and "1500" are the same: here the point separates thousands.
 * @param {string} text
 * @return {number} Meters, or NaN when it is not a possible elevation.
 */
export function parseElevation(text) {
  const value = Number(text.trim().replace(/\s*m$/i, '').replace(/[.\s](?=\d{3}$)/, ''));
  return value >= 0 && value <= MAX_ELEVATION_M ? value : NaN;
}

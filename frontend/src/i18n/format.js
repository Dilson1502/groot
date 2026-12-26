/**
 * @fileoverview Write the formats that the languages share, and the names of
 * the places,
 * which are the same in all of them.
 */

/** @import {Place} from '../types.js' */

/** Write the names of the places in Spanish. */
const PLACE_LOCALE = 'es';

/**
 * Create the function that writes the numbers of a language.
 * @param {string} locale Language and country, such as "en-US".
 * @return {(value: number, decimals?: number) => string} Receives a number and
 *     the digits after the decimal mark, none by default.
 */
export function createNumberFormatter(locale) {
  return (value, decimals = 0) =>
    value.toLocaleString(locale, {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
      signDisplay: 'negative', // Avoid "-0.00".
    });
}

/**
 * Write a date in words.
 * @param {string} date Date as YYYY-MM-DD.
 * @param {string} locale Language and country, such as "en-US".
 * @return {string} The date.
 */
export function formatDate(date, locale) {
  return new Date(date).toLocaleDateString(locale, {
    dateStyle: 'long',
    timeZone: 'UTC',
  });
}

/**
 * Turn the uppercase name of a place into title case.
 * @param {string} text Name in capitals.
 * @return {string} Name in title case.
 */
export function convertToTitleCase(text) {
  const minor = new Set(['de', 'del', 'la', 'las', 'los', 'el', 'y']);
  const words = text.toLocaleLowerCase(PLACE_LOCALE).split(' ');
  const titled = words.map((word, i) => {
    if (i && minor.has(word)) return word;
    return word.replace(/(?:^[^\p{L}]*|\.)\p{L}/gu, (start) =>
      start.toLocaleUpperCase(PLACE_LOCALE),
    );
  });
  return titled.join(' ');
}

/**
 * Write the full name of a municipality.
 * @param {Place} municipality Municipality.
 * @return {string} Name and department.
 */
export function formatPlaceName({name, department}) {
  return `${convertToTitleCase(name)}, ${convertToTitleCase(department)}`;
}

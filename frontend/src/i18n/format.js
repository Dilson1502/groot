/**
 * @fileoverview Formats that the languages share, and the names of the places,
 * which are the same in all of them.
 */

/** @import {Place} from '../types.js' */

/** The names of the places are in Spanish. */
const PLACE_LOCALE = 'es';

/**
 * Creates the function that writes the numbers of a language.
 * @param {string} locale Language and country, such as "en-US".
 * @return {(value: number, decimals?: number) => string} Receives a number and
 *     the digits after the decimal mark, none by default.
 */
export function numberFormatter(locale) {
  return (value, decimals = 0) =>
    value.toLocaleString(locale, {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
      signDisplay: 'negative', // Avoids "-0.00".
    });
}

/**
 * Writes a date in words.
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
 * Turns the uppercase name of a place into title case.
 * @param {string} text Name in capitals.
 * @return {string} Name in title case.
 */
export function titleCase(text) {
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
 * Writes the full name of a municipality.
 * @param {Place} municipality Municipality.
 * @return {string} Name and department.
 */
export function placeName({name, department}) {
  return `${titleCase(name)}, ${titleCase(department)}`;
}

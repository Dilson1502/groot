/**
 * @fileoverview Read and write the amounts that the person types: hectares and
 * money. No DOM access.
 */

/** @import {Currency} from '../types.js' */

/**
 * Write a number with the marks of a language.
 * @typedef {(value: number, decimals?: number) => string} NumberFormatter
 */

/** Accept at most the cents of a price. */
const MAX_DECIMALS = 2;
const DECIMAL_BASE = 10;
/** Recognize whole numbers with their thousands apart, such as "17.200". */
const GROUPED = /^[1-9]\d{0,2}([.,]\d{3})+$/;

/**
 * Join the digits before and after a decimal mark.
 * @param {string} text Digits and marks.
 * @param {number} cut Position of the decimal mark, or -1 without one.
 * @return {number} The number, or zero when there are no digits.
 */
function joinDigits(text, cut) {
  const whole = cut < 0 ? text : text.slice(0, cut);
  const decimals = cut < 0 ? '' : text.slice(cut);
  const [units, rest] = [whole, decimals].map((t) => t.replace(/\D/g, ''));
  return Number(`${units}.${rest}0`);
}

/**
 * Find the decimal mark of a language.
 * @param {NumberFormatter} formatNumber Writes the numbers of the language.
 * @return {string} A comma or a point.
 */
function findDecimalMark(formatNumber) {
  return formatNumber(0, 1).charAt(1);
}

/**
 * Read an amount that may have decimals, in dollars or hectares. "7,500" and
 * "7.500" are thousands; "5,5" and "5.50" have decimals.
 * @param {string} text What the person typed.
 * @return {number} The amount, or zero when there is none.
 */
export function parseAmount(text) {
  const typed = text.replace(/[^\d.,]/g, '');
  if (GROUPED.test(typed)) return joinDigits(typed, -1);
  return joinDigits(
    typed,
    Math.max(typed.lastIndexOf(','), typed.lastIndexOf('.')),
  );
}

/**
 * Read an amount in pesos. They need no decimals, so a mark separates thousands
 * unless it is the decimal one of the language and no three digits follow it.
 * @param {string} text What the person typed.
 * @param {NumberFormatter} formatNumber Writes the numbers of the language.
 * @return {number} The amount, or zero when there is none.
 */
export function parsePesos(text, formatNumber) {
  const typed = text.replace(/[^\d.,]/g, '');
  if (GROUPED.test(typed)) return joinDigits(typed, -1);
  return joinDigits(typed, typed.indexOf(findDecimalMark(formatNumber)));
}

/**
 * Read an amount of money.
 * @param {string} text What the person typed.
 * @param {Currency} currency Its currency.
 * @param {NumberFormatter} formatNumber Writes the numbers of the language.
 * @return {number} The amount, or zero when there is none.
 */
export function parseMoney(text, currency, formatNumber) {
  return currency === 'pesos'
    ? parsePesos(text, formatNumber)
    : parseAmount(text);
}

/**
 * Separate the thousands of an amount in pesos while the person types it.
 * @param {string} text What the field has.
 * @param {NumberFormatter} formatNumber Writes the numbers of the language.
 * @return {string} The same amount, with the decimals as they were typed.
 */
export function groupPesos(text, formatNumber) {
  const typed = text.replace(/[^\d.,]/g, '');
  if (!/\d/.test(typed)) return '';
  const whole = Math.floor(parsePesos(typed, formatNumber));
  const mark = findDecimalMark(formatNumber);
  const cut = GROUPED.test(typed) ? -1 : typed.indexOf(mark);
  const decimals =
    cut < 0
      ? ''
      : mark + typed.slice(cut).replace(/\D/g, '').slice(0, MAX_DECIMALS);
  return formatNumber(whole) + decimals;
}

/**
 * Write an amount as the person would type it, to put it in a field.
 * @param {number} value Amount.
 * @param {NumberFormatter} formatNumber Writes the numbers of the language.
 * @return {string} The amount with the decimals it needs, or nothing for zero.
 */
export function writeAmount(value, formatNumber) {
  const cents = DECIMAL_BASE ** MAX_DECIMALS;
  const rounded = Math.round(value * cents) / cents;
  if (!rounded) return '';
  const [, decimals = ''] = String(rounded).split('.');
  return formatNumber(rounded, decimals.length);
}

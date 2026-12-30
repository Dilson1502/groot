/**
 * @fileoverview Write the formats that the languages share, and the names of
 * the places, which are the same in all of them.
 */

/** @import {Currency, Place} from '../types.js' */

/** Write the names of the places in Spanish. */
const PLACE_LOCALE = 'es';

const THOUSAND = 1e3;
const MILLION = 1e6;
/** Write the millions without decimals from this amount on. */
const WHOLE_MILLIONS = 1e8;
/** Write the cents of the dollars below this amount. */
const CENTS_LIMIT = 100;
const CENTS = 100;
/**
 * Round the prices in pesos to these steps, each one from an amount on.
 * @type {Array<{from: number, step: number}>}
 */
const PESO_STEPS = [
  {from: 1e5, step: 1000},
  {from: 1000, step: 10},
  {from: 0, step: 1},
];
/** Ignore the noise of a division when rounding up. */
const NOISE = 1e-9;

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
 * Tell how a language writes money.
 * @typedef {object} MoneyStyle
 * @property {(value: number, decimals?: number) => string} formatNumber Writes
 *     a number.
 * @property {Record<Currency, string>} symbols What goes before each amount.
 * @property {string} millions What goes after an amount in millions.
 */

/**
 * Create the function that writes the money of a language in few digits. Pesos
 * are rounded to thousands, because the forecast is not more precise.
 * @param {MoneyStyle} style How the language writes money.
 * @return {(value: number, currency: Currency) => string} Receives an amount
 *     and its currency, and ignores the sign.
 */
export function createMoneyFormatter({formatNumber, symbols, millions}) {
  return (value, currency) => {
    const amount = Math.abs(value);
    const symbol = symbols[currency];
    if (currency === 'dollars') {
      const decimals = amount > 0 && amount < CENTS_LIMIT ? 2 : 0;
      return `${symbol}${formatNumber(amount, decimals)}`;
    }
    const rounded = Math.round(amount / THOUSAND) * THOUSAND;
    if (rounded >= MILLION) {
      const decimals = rounded < WHOLE_MILLIONS ? 1 : 0;
      return `${symbol}${formatNumber(amount / MILLION, decimals)} ${millions}`;
    }
    return `${symbol}${formatNumber(amount < THOUSAND ? amount : rounded)}`;
  };
}

/**
 * Create the function that writes the lowest price that covers some expenses.
 * It rounds up, so that the price never falls short.
 * @param {MoneyStyle} style How the language writes money.
 * @return {(value: number, currency: Currency) => string} Receives a price and
 *     its currency.
 */
export function createMinimumFormatter({formatNumber, symbols}) {
  return (value, currency) => {
    /**
     * Round up to a multiple of a step.
     * @param {number} step Step.
     * @return {number} The multiple.
     */
    const roundUp = (step) => Math.ceil(value / step - NOISE) * step;
    const symbol = symbols[currency];
    if (currency === 'dollars') {
      return value < CENTS_LIMIT
        ? `${symbol}${formatNumber(Math.ceil(value * CENTS - NOISE) / CENTS, 2)}`
        : `${symbol}${formatNumber(roundUp(1))}`;
    }
    const step = PESO_STEPS.find(({from}) => value >= from)?.step ?? 1;
    return `${symbol}${formatNumber(roundUp(step))}`;
  };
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

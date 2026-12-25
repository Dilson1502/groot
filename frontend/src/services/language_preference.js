/**
 * @fileoverview Remembers the language that the person chose. No DOM access.
 */

import {DEFAULT_LANGUAGE, MESSAGES} from '../i18n/index.js';

/** @import {Language} from '../types.js' */

const STORAGE_KEY = 'language';
const PARAMETER = 'lang';

/**
 * Checks a value that comes from outside the page.
 * @param {string|null|undefined} value Value of the address or the storage.
 * @return {value is Language} Whether the page has that language.
 */
export function isLanguage(value) {
  return typeof value === 'string' && Object.hasOwn(MESSAGES, value);
}

/**
 * Chooses the first language: the one of the address, so that a link can be
 * shared in a language, then the one of the last visit, then the default.
 * @param {string} address Address of the page.
 * @param {Pick<Storage, 'getItem'>|null} storage Browser storage, or null when
 *     it is not available.
 * @return {Language} The language.
 */
export function readLanguage(address, storage) {
  const linked = new URL(address).searchParams.get(PARAMETER);
  if (isLanguage(linked)) return linked;
  const stored = storage?.getItem(STORAGE_KEY);
  return isLanguage(stored) ? stored : DEFAULT_LANGUAGE;
}

/**
 * Stores the chosen language for the next visit.
 * @param {Language} language Chosen language.
 * @param {Pick<Storage, 'setItem'>|null} storage Browser storage, or null when
 *     it is not available.
 * @return {void}
 */
export function storeLanguage(language, storage) {
  try {
    storage?.setItem(STORAGE_KEY, language);
  } catch {
    // Without space or in private mode, the choice lasts as long as the page.
  }
}

/**
 * Writes the address of the page in a language.
 * @param {string} address Current address.
 * @param {Language} language Language of the link.
 * @return {string} The same address with the language.
 */
export function addressIn(address, language) {
  const url = new URL(address);
  url.searchParams.set(PARAMETER, language);
  return url.href;
}

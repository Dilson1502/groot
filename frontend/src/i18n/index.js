/**
 * @fileoverview Offer the languages of the page and the texts of the current
 * one.
 *
 * To offer another language, translate `en.js` to a new file, add it to
 * `MESSAGES` and to the type `Language`, and add its button to `index.html`.
 */

import * as en from './en.js';
import * as es from './es.js';

/** @import {Language} from '../types.js' */

/**
 * Define what every language must have, from the English texts.
 * @typedef {typeof en} Messages
 */

/** @type {Record<Language, Messages>} */
export const MESSAGES = {es, en};

/**
 * Start in the language of most of the readers.
 * @type {Language}
 */
export const DEFAULT_LANGUAGE = 'es';

/**
 * Hold the texts of the current language. Read them when they are shown, not
 * when a
 * module loads, because the person can change the language at any time.
 * @type {Messages}
 */
export let messages = MESSAGES[DEFAULT_LANGUAGE];

/**
 * Change the language of the texts that are read from now on.
 * @param {Language} language New language.
 * @return {void}
 */
export function setLanguage(language) {
  messages = MESSAGES[language];
}

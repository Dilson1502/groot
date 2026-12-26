/**
 * @fileoverview Store the municipalities to compare in the browser: one list
 * per
 * crop, because the yields of different crops cannot be compared. No DOM
 * access.
 */

import {CROPS} from './summaries.js';

/** @import {ComparedMunicipality, Crop} from '../types.js' */

/** Accept at most this number of municipalities of a crop. */
export const LIMIT = 4;

const STORAGE_KEY = 'compared-municipalities';
const SLOTS = Array.from({length: LIMIT}, (_, i) => i);

/** @typedef {'added'|'duplicate'|'full'} AddOutcome */

/**
 * List the outcomes of adding a municipality.
 * @type {{ADDED: AddOutcome, DUPLICATE: AddOutcome, FULL: AddOutcome}}
 */
export const AddResult = {
  ADDED: 'added',
  DUPLICATE: 'duplicate',
  FULL: 'full',
};

/** Store the compared municipalities of each crop. */
export class ComparisonList {
  /**
   * Load the lists of earlier visits.
   * @param {Pick<Storage, 'getItem'|'setItem'>|null} storage Browser storage,
   *     or null when it is not available.
   * @param {(crop: Crop, code: string) => boolean} isValid Tells whether a
   *     municipality has the crop. The data may have changed since then.
   */
  constructor(storage, isValid) {
    this.storage_ = storage;
    this.isValid_ = isValid;
    this.lists_ = this.read_();
  }

  /**
   * Copy the list of a crop.
   * @param {Crop} crop Crop.
   * @return {ComparedMunicipality[]} Its municipalities, in order of arrival.
   */
  get(crop) {
    return [...this.lists_[crop]];
  }

  /**
   * Tell whether a municipality is in the list of a crop.
   * @param {Crop} crop Crop.
   * @param {string} code Code of the municipality.
   * @return {boolean} Whether it is.
   */
  has(crop, code) {
    return this.lists_[crop].some((entry) => entry.code === code);
  }

  /**
   * Add a municipality, with a color that no other one has.
   * @param {Crop} crop Crop.
   * @param {string} code Code of the municipality.
   * @return {AddOutcome} Whether it was added and, if not, why.
   */
  add(crop, code) {
    if (this.has(crop, code)) return AddResult.DUPLICATE;
    const list = this.lists_[crop];
    const slot = SLOTS.find((free) => !list.some((e) => e.slot === free));
    if (slot === undefined) return AddResult.FULL;
    this.lists_[crop] = [...list, {code, slot}];
    this.save_();
    return AddResult.ADDED;
  }

  /**
   * Remove a municipality. The others keep their colors.
   * @param {Crop} crop Crop.
   * @param {string} code Code of the municipality.
   * @return {void}
   */
  remove(crop, code) {
    this.lists_[crop] = this.lists_[crop].filter((e) => e.code !== code);
    this.save_();
  }

  /**
   * Read the stored lists and leave out what is damaged or out of date.
   * @return {Record<Crop, ComparedMunicipality[]>} The lists.
   * @private
   */
  read_() {
    /** @type {any} */
    let stored = null;
    try {
      stored = JSON.parse(this.storage_?.getItem(STORAGE_KEY) ?? 'null');
    } catch {
      // Ignore damaged data, which must not prevent the page from loading.
    }
    /** @type {Record<Crop, ComparedMunicipality[]>} */
    const lists = {coffee: [], cocoa: []};
    for (const crop of CROPS) {
      const entries = Array.isArray(stored?.[crop]) ? stored[crop] : [];
      for (const {code, slot} of entries.filter(Boolean)) {
        const isFree = !lists[crop].some(
          (e) => e.slot === slot || e.code === code,
        );
        if (isFree && SLOTS.includes(slot) && this.isValid_(crop, code)) {
          lists[crop].push({code, slot});
        }
      }
    }
    return lists;
  }

  /**
   * Store the lists.
   * @return {void}
   * @private
   */
  save_() {
    try {
      this.storage_?.setItem(STORAGE_KEY, JSON.stringify(this.lists_));
    } catch {
      // Keep them only while the page is open, without space or in private
      // mode.
    }
  }
}

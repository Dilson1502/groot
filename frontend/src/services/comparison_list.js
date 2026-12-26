/**
 * @fileoverview Municipalities to compare, stored in the browser: one list per
 * crop, because the yields of different crops cannot be compared. No DOM
 * access.
 */

import {CROPS} from './summaries.js';

/** @import {ComparedMunicipality, Crop} from '../types.js' */

/** Highest number of municipalities of a crop. */
export const LIMIT = 4;

const STORAGE_KEY = 'compared-municipalities';
const SLOTS = Array.from({length: LIMIT}, (_, i) => i);

/** @typedef {'added'|'duplicate'|'full'} AddOutcome */

/**
 * Outcomes of adding a municipality.
 * @type {{ADDED: AddOutcome, DUPLICATE: AddOutcome, FULL: AddOutcome}}
 */
export const AddResult = {
  ADDED: 'added',
  DUPLICATE: 'duplicate',
  FULL: 'full',
};

/** Stores the compared municipalities of each crop. */
export class ComparisonList {
  /**
   * Loads the lists of earlier visits.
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
   * Copies the list of a crop.
   * @param {Crop} crop Crop.
   * @return {ComparedMunicipality[]} Its municipalities, in order of arrival.
   */
  of(crop) {
    return [...this.lists_[crop]];
  }

  /**
   * Tells whether a municipality is in the list of a crop.
   * @param {Crop} crop Crop.
   * @param {string} code Code of the municipality.
   * @return {boolean} Whether it is.
   */
  has(crop, code) {
    return this.lists_[crop].some((entry) => entry.code === code);
  }

  /**
   * Adds a municipality, with a color that no other one has.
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
   * Removes a municipality. The others keep their colors.
   * @param {Crop} crop Crop.
   * @param {string} code Code of the municipality.
   * @return {void}
   */
  remove(crop, code) {
    this.lists_[crop] = this.lists_[crop].filter((e) => e.code !== code);
    this.save_();
  }

  /**
   * Reads the stored lists and leaves out what is damaged or out of date.
   * @return {Record<Crop, ComparedMunicipality[]>} The lists.
   * @private
   */
  read_() {
    /** @type {any} */
    let stored = null;
    try {
      stored = JSON.parse(this.storage_?.getItem(STORAGE_KEY) ?? 'null');
    } catch {
      // Damaged data must not prevent the page from loading.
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
   * Stores the lists.
   * @return {void}
   * @private
   */
  save_() {
    try {
      this.storage_?.setItem(STORAGE_KEY, JSON.stringify(this.lists_));
    } catch {
      // Without space or in private mode, they last as long as the page.
    }
  }
}

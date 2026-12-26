/**
 * @fileoverview List of up to four sites, stored in the browser. No DOM access.
 */

import {CROPS} from './summaries.js';

/** @import {ComparedSite, Crop, Point, StoredSite} from '../types.js' */

/** Highest number of sites. */
export const LIMIT = 4;

const STORAGE_KEY = 'compared-sites-v2';

/** @typedef {'added'|'duplicate'|'full'} AddOutcome */

/**
 * Outcomes of adding a site.
 * @type {{ADDED: AddOutcome, DUPLICATE: AddOutcome, FULL: AddOutcome}}
 */
export const AddResult = {
  ADDED: 'added',
  DUPLICATE: 'duplicate',
  FULL: 'full',
};

/** Stores the compared sites. */
export class ComparisonList {
  /**
   * Loads the sites of earlier visits.
   * @param {Pick<Storage, 'getItem'|'setItem'>|null} storage Browser storage,
   *     or null when it is not available.
   */
  constructor(storage) {
    this.storage_ = storage;
    this.sites_ = this.read_();
  }

  /**
   * Copies the list.
   * @return {StoredSite[]} The sites.
   */
  get sites() {
    return [...this.sites_];
  }

  /**
   * Adds a site.
   * @param {ComparedSite} site Site to add.
   * @return {AddOutcome} Whether it was added and, if not, why.
   */
  add(site) {
    const id = siteId(site);
    if (this.sites_.some((s) => siteId(s) === id)) return AddResult.DUPLICATE;
    if (this.sites_.length >= LIMIT) return AddResult.FULL;
    this.sites_ = withSlots([...this.sites_, site]);
    this.save_();
    return AddResult.ADDED;
  }

  /**
   * Removes a site.
   * @param {string} id Identifier given by `siteId`.
   * @return {void}
   */
  remove(id) {
    this.sites_ = this.sites_.filter((s) => siteId(s) !== id);
    this.save_();
  }

  /**
   * Reads the stored sites and leaves out the damaged ones.
   * @return {StoredSite[]} The sites.
   * @private
   */
  read_() {
    try {
      const list = JSON.parse(this.storage_?.getItem(STORAGE_KEY) ?? '[]');
      if (!Array.isArray(list)) return [];
      return withSlots(list.filter(isSite).slice(0, LIMIT));
    } catch {
      return []; // Damaged data must not prevent the page from loading.
    }
  }

  /**
   * Stores the list.
   * @return {void}
   * @private
   */
  save_() {
    try {
      this.storage_?.setItem(STORAGE_KEY, JSON.stringify(this.sites_));
    } catch {
      // Without space or in private mode, the list lasts as long as the page.
    }
  }
}

/**
 * Gives a free slot to the sites that do not have their own.
 * @param {Array<ComparedSite & {slot?: number}>} sites Up to `LIMIT` sites.
 * @return {StoredSite[]} The sites, in the same order.
 */
function withSlots(sites) {
  const slots = Array.from({length: LIMIT}, (_, i) => i);
  /** @type {Set<number>} */
  const used = new Set();
  const kept = sites.map(({slot}) => {
    if (slot === undefined || !slots.includes(slot) || used.has(slot)) {
      return null;
    }
    used.add(slot);
    return slot;
  });
  const free = slots.filter((slot) => !used.has(slot));
  return sites.map((site, i) => ({
    ...site,
    slot: kept[i] ?? /** @type {number} */ (free.shift()),
  }));
}

/**
 * Checks a stored value.
 * @param {any} value Value read from the storage.
 * @return {value is ComparedSite} Whether it is a site.
 */
function isSite(value) {
  return (
    Number.isFinite(value?.lat) &&
    Number.isFinite(value.lon) &&
    CROPS.includes(value.crop)
  );
}

/**
 * Identifies a site by crop and coordinates.
 * @param {Point & {crop: Crop}} site Site.
 * @return {string} The identifier.
 */
export function siteId(site) {
  return `${site.crop}:${site.lat.toFixed(4)},${site.lon.toFixed(4)}`;
}

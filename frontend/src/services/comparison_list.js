/**
 * @fileoverview List of up to four sites, stored in the browser. No DOM access.
 */

/** @const {number} */
export const LIMIT = 4;

const STORAGE_KEY = 'compared-sites-v2';
const CROPS = ['coffee', 'cocoa'];

/** @enum {string} Outcome of adding a site. */
export const AddResult = {ADDED: 'added', DUPLICATE: 'duplicate', FULL: 'full'};

/** Stores the compared sites. */
export class ComparisonList {
  /** @param {?Storage} storage Browser storage, or null when it is not available. */
  constructor(storage) {
    this.storage_ = storage;
    this.sites_ = this.read_();
  }

  /** @return {!Array<!Object>} Copy of the list. */
  get sites() {
    return [...this.sites_];
  }

  /**
   * Adds a site.
   * @param {{lat: number, lon: number, name: string, crop: string}} site
   * @return {!AddResult}
   */
  add(site) {
    if (this.sites_.some((s) => siteId(s) === siteId(site))) return AddResult.DUPLICATE;
    if (this.sites_.length >= LIMIT) return AddResult.FULL;
    this.sites_.push(site);
    this.save_();
    return AddResult.ADDED;
  }

  /** @param {string} id Identifier given by `siteId`. */
  remove(id) {
    this.sites_ = this.sites_.filter((s) => siteId(s) !== id);
    this.save_();
  }

  /** @private */
  read_() {
    try {
      const list = JSON.parse(this.storage_?.getItem(STORAGE_KEY) ?? '[]');
      return (Array.isArray(list) ? list : [])
          .filter((s) => Number.isFinite(s?.lat) && Number.isFinite(s?.lon) &&
              CROPS.includes(s.crop)).slice(0, LIMIT);
    } catch {
      return [];  // Damaged data must not prevent the page from loading.
    }
  }

  /** @private */
  save_() {
    try {
      this.storage_?.setItem(STORAGE_KEY, JSON.stringify(this.sites_));
    } catch {
      // Without space or in private mode, the list lasts as long as the page.
    }
  }
}

/**
 * Identifies a site by crop and coordinates.
 * @param {!Object} site
 * @return {string}
 */
export function siteId(site) {
  return `${site.crop}:${site.lat.toFixed(4)},${site.lon.toFixed(4)}`;
}

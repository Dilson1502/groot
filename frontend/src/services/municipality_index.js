/**
 * @fileoverview Finds municipalities by name. No DOM access.
 */

/** @import {Place} from '../types.js' */

/**
 * Removes accents, capitals and symbols.
 * @param {string} text Text to compare.
 * @return {string} Simplified text.
 */
function simplify(text) {
  const plain = text.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
  return plain.replace(/[^a-z0-9]+/g, ' ').trim();
}

/**
 * Index by name, with and without the department.
 * @template {Place} T
 */
export class MunicipalityIndex {
  /**
   * Builds the index.
   * @param {T[]} municipalities Municipalities to find.
   */
  constructor(municipalities) {
    /** @type {Map<string, T[]>} */
    this.byName_ = new Map();
    for (const m of municipalities) {
      for (const name of [`${m.name} ${m.department}`, m.name]) {
        const key = simplify(name);
        this.byName_.set(key, [...this.find(name), m]);
      }
    }
  }

  /**
   * Finds the municipalities with a name.
   * @param {string} text Name, with or without the department.
   * @return {T[]} Matches; several when the name is ambiguous.
   */
  find(text) {
    return this.byName_.get(simplify(text)) ?? [];
  }
}

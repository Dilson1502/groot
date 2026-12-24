/**
 * @fileoverview Finds municipalities by name. No DOM access.
 */

/** Text without accents or capitals. */
function simplify(text) {
  return text.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase()
      .replace(/[^a-z0-9]+/g, ' ').trim();
}

/** Index by name, with and without the department. */
export class MunicipalityIndex {
  /** @param {!Array<{name: string, department: string}>} municipalities */
  constructor(municipalities) {
    this.byName_ = new Map();
    for (const m of municipalities) {
      for (const key of [simplify(`${m.name} ${m.department}`), simplify(m.name)]) {
        this.byName_.set(key, [...(this.byName_.get(key) ?? []), m]);
      }
    }
  }

  /**
   * @param {string} text
   * @return {!Array<!Object>} Municipalities with that name; several when it is ambiguous.
   */
  find(text) {
    return this.byName_.get(simplify(text)) ?? [];
  }
}

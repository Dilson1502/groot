/**
 * @fileoverview Order and find the municipalities. No DOM access.
 */

/** @import {Place} from '../types.js' */

/** Sort the names in Spanish: accents do not change the order. */
const COLLATOR = new Intl.Collator('es');

/**
 * Group the municipalities by department, everything in alphabetical order.
 * @template {Place} T
 * @param {T[]} municipalities Municipalities, in any order.
 * @return {Map<string, T[]>} Municipalities, by department.
 */
export function groupByDepartment(municipalities) {
  const sorted = municipalities.toSorted(
    (a, b) =>
      COLLATOR.compare(a.department, b.department) ||
      COLLATOR.compare(a.name, b.name),
  );
  return Map.groupBy(sorted, (m) => m.department);
}

/**
 * Remove accents and capitals, which people often leave out.
 * @param {string} text Text.
 * @return {string} The simplified text.
 */
function simplify(text) {
  return text.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
}

/**
 * Find the municipalities whose name or department has a text. Those whose
 * name starts with it go first.
 * @template {Place} T
 * @param {T[]} municipalities Municipalities, in any order.
 * @param {string} text What the person typed.
 * @return {T[]} The ones found, or none for an empty text.
 */
export function searchMunicipalities(municipalities, text) {
  const wanted = simplify(text.trim());
  if (!wanted) return [];
  /**
   * Tell how well a municipality fits: less is better.
   * @param {T} place Municipality.
   * @return {number} Position of its group.
   */
  const rank = ({name}) => {
    const found = simplify(name).indexOf(wanted);
    if (found === 0) return 0;
    return found > 0 ? 1 : 2;
  };
  return municipalities
    .filter((m) => simplify(`${m.name} ${m.department}`).includes(wanted))
    .sort((a, b) => rank(a) - rank(b) || COLLATOR.compare(a.name, b.name));
}

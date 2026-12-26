/**
 * @fileoverview Orders the municipalities for the lists of the form. No DOM
 * access.
 */

/** @import {Place} from '../types.js' */

/** Sorts the names in Spanish: accents do not change the order. */
const COLLATOR = new Intl.Collator('es');

/**
 * Groups the municipalities by department, everything in alphabetical order.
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

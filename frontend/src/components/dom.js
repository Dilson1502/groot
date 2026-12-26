/**
 * @fileoverview Finds and creates elements. Text always enters as text, never as HTML.
 */

/** @typedef {Node|string|null|undefined} Child */
/** @typedef {Record<string, unknown>} Attributes */

const SVG_NAMESPACE = 'http://www.w3.org/2000/svg';

/**
 * Finds an element of the page.
 * @param {string} id Identifier.
 * @return {HTMLElement} The element.
 */
export function byId(id) {
  const node = document.getElementById(id);
  if (!node) throw new Error(`Missing element: ${id}`);
  return node;
}

/**
 * Finds a text field of the page.
 * @param {string} id Identifier.
 * @return {HTMLInputElement} The field.
 */
export function inputById(id) {
  return /** @type {HTMLInputElement} */ (byId(id));
}

/**
 * Finds a list of options of the page.
 * @param {string} id Identifier.
 * @return {HTMLSelectElement} The list.
 */
export function selectById(id) {
  return /** @type {HTMLSelectElement} */ (byId(id));
}

/**
 * Sets attributes and appends children.
 * @template {Element} T
 * @param {T} node Element to complete.
 * @param {Attributes} attributes Keys such as "onclick" register events.
 * @param {Array<Child|Child[]>} children Empty ones are left out.
 * @return {T} The same element.
 */
function complete(node, attributes, children) {
  for (const [key, value] of Object.entries(attributes)) {
    if (key.startsWith('on')) {
      node.addEventListener(key.slice(2), /** @type {EventListener} */ (value));
    } else if (value !== null && value !== undefined) {
      node.setAttribute(key, String(value));
    }
  }
  for (const child of children.flat()) {
    if (child !== null && child !== undefined) node.append(child);
  }
  return node;
}

/**
 * Creates an HTML element.
 * @param {string} tag Name of the element.
 * @param {Attributes} attributes Keys such as "onclick" register events.
 * @param {...(Child|Child[])} children Content.
 * @return {HTMLElement} The element.
 */
export function h(tag, attributes = {}, ...children) {
  return complete(document.createElement(tag), attributes, children);
}

/**
 * Creates an SVG element.
 * @param {string} tag Name of the element.
 * @param {Attributes} attributes Attributes.
 * @param {...(Child|Child[])} children Content.
 * @return {SVGElement} The element.
 */
export function s(tag, attributes = {}, ...children) {
  return complete(
    document.createElementNS(SVG_NAMESPACE, tag),
    attributes,
    children,
  );
}

/**
 * Creates a table with headers.
 * @param {string[]} headers Titles of the columns.
 * @param {string[][]} rows The first cell is the header of its row.
 * @return {HTMLElement} The table.
 */
export function table(headers, rows) {
  const titles = headers.map((title) => h('th', {scope: 'col'}, title));
  const body = rows.map(([first, ...rest]) =>
    h(
      'tr',
      {},
      h('th', {scope: 'row'}, first),
      rest.map((cell) => h('td', {}, cell)),
    ),
  );
  return h(
    'table',
    {},
    h('thead', {}, h('tr', {}, titles)),
    h('tbody', {}, body),
  );
}

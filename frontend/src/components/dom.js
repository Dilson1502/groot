/**
 * @fileoverview Creates elements. Text always enters as text, never as HTML.
 */

const SVG_NAMESPACE = 'http://www.w3.org/2000/svg';

/** Sets attributes and appends children. */
function complete(node, attributes, children) {
  for (const [key, value] of Object.entries(attributes)) {
    if (key.startsWith('on')) node.addEventListener(key.slice(2), value);
    else if (value !== null && value !== undefined) node.setAttribute(key, value);
  }
  node.append(...children.flat().filter((c) => c !== null && c !== undefined));
  return node;
}

/**
 * Creates an HTML element.
 * @param {string} tag
 * @param {!Object=} attributes Keys such as "onclick" or "oninput" register events.
 * @param {...(Node|string|null|!Array)} children
 * @return {!HTMLElement}
 */
export function h(tag, attributes = {}, ...children) {
  return complete(document.createElement(tag), attributes, children);
}

/**
 * Creates an SVG element.
 * @param {string} tag
 * @param {!Object=} attributes
 * @param {...(Node|string|null|!Array)} children
 * @return {!SVGElement}
 */
export function s(tag, attributes = {}, ...children) {
  return complete(document.createElementNS(SVG_NAMESPACE, tag), attributes, children);
}

/**
 * Table with headers.
 * @param {!Array<string>} headers
 * @param {!Array<!Array<string>>} rows The first cell is the header of its row.
 * @return {!HTMLElement}
 */
export function table(headers, rows) {
  return h('table', {},
      h('thead', {}, h('tr', {}, headers.map((t) => h('th', {scope: 'col'}, t)))),
      h('tbody', {}, rows.map(([first, ...rest]) => h('tr', {},
          h('th', {scope: 'row'}, first), rest.map((c) => h('td', {}, c))))));
}

/**
 * @fileoverview Creación de elementos. El texto siempre entra como texto, nunca como HTML.
 */

const SVG = 'http://www.w3.org/2000/svg';

/** Aplica atributos y añade hijos. */
function completar(nodo, atributos, hijos) {
  for (const [clave, valor] of Object.entries(atributos)) {
    if (clave.startsWith('on')) nodo.addEventListener(clave.slice(2), valor);
    else if (valor !== null && valor !== undefined) nodo.setAttribute(clave, valor);
  }
  nodo.append(...hijos.flat().filter((h) => h !== null && h !== undefined));
  return nodo;
}

/**
 * Crea un elemento HTML.
 * @param {string} etiqueta
 * @param {!Object=} atributos Las claves «onclick», «oninput»… registran eventos.
 * @param {...(Node|string|null|!Array)} hijos
 * @return {!HTMLElement}
 */
export function h(etiqueta, atributos = {}, ...hijos) {
  return completar(document.createElement(etiqueta), atributos, hijos);
}

/**
 * Crea un elemento SVG.
 * @param {string} etiqueta
 * @param {!Object=} atributos
 * @param {...(Node|string|null|!Array)} hijos
 * @return {!SVGElement}
 */
export function s(etiqueta, atributos = {}, ...hijos) {
  return completar(document.createElementNS(SVG, etiqueta), atributos, hijos);
}

/**
 * Número con formato colombiano.
 * @param {number} valor
 * @param {number=} decimales
 * @return {string}
 */
export function numero(valor, decimales = 0) {
  return valor.toLocaleString('es-CO', {
    minimumFractionDigits: decimales, maximumFractionDigits: decimales,
    signDisplay: 'negative',  // Evita «-0,00».
  });
}

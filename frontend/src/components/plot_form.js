/**
 * @fileoverview Ask for the coordinates and the elevation of a plot, if wanted.
 */

import {messages} from '../i18n/index.js';
import {
  MAX_ELEVATION_M,
  parseCoordinates,
  parseElevation,
} from '../services/coordinates.js';
import {h} from './dom.js';

/** @import {Place, Point, Site} from '../types.js' */

/**
 * Tell what to do after a point: nothing else, correct it or answer whether the
 * plot is in the municipality of a nearer seat.
 * @typedef {{error: string}|{nearer: Place, onChange: () => void,
 *     onStay: () => void}|null} PointAnswer
 */

/**
 * @typedef {object} PlotFormOptions
 * @property {Site} site Place in use.
 * @property {Place} municipality Chosen municipality.
 * @property {(point: Point, elevation: number|null) => Promise<PointAnswer>
 *     } onPoint Receives the point.
 * @property {() => void} onReset Goes back to the seat.
 */

/**
 * Create a text field with its label.
 * @param {string} label Label.
 * @param {string} value Initial value.
 * @param {Record<string, string>} attributes Other attributes.
 * @return {{node: HTMLElement, input: HTMLInputElement}} The label, which
 *     holds the field, and the field.
 */
function createField(label, value, attributes) {
  const input = /** @type {HTMLInputElement} */ (
    h('input', {
      autocomplete: 'off',
      value,
      ...attributes,
    })
  );
  return {node: h('label', {class: 'field'}, label, input), input};
}

/**
 * Create the form of the plot.
 * @param {PlotFormOptions} options Place in use and events.
 * @return {Node[]} Content of the panel.
 */
export function createPlotForm({site, municipality, onPoint, onReset}) {
  const {PLOT} = messages;
  const coordinates = createField(
    PLOT.coordinates,
    `${site.lat}, ${site.lon}`,
    {
      'name': 'coordinates',
      'placeholder': '1.85, -76.05',
      'aria-describedby': 'plot-error',
    },
  );
  const elevation = createField(PLOT.elevation, String(site.elevation ?? ''), {
    'name': 'elevation',
    'inputmode': 'numeric',
    'aria-describedby': 'plot-error',
  });
  if (!site.isPlot) {
    // Clear the elevation of the seat, which is not the one of another point.
    coordinates.input.addEventListener(
      'input',
      () => {
        elevation.input.value = '';
      },
      {once: true},
    );
  }
  const error = h('p', {id: 'plot-error', class: 'notice', role: 'alert'});
  const answer = h('div', {class: 'stack', role: 'alert'});
  const actions = h(
    'div',
    {class: 'stack'},
    h('button', {type: 'submit', class: 'primary'}, PLOT.save),
    h(
      'button',
      {type: 'button', class: 'link-button', onclick: onReset},
      PLOT.reset,
    ),
  );

  /**
   * Explain what must be corrected.
   * @param {string} text Explanation.
   * @param {HTMLInputElement} input Field to correct.
   * @return {void}
   */
  const reject = (text, input) => {
    error.textContent = text;
    input.setAttribute('aria-invalid', 'true');
    input.focus();
  };

  /**
   * Ask whether the plot is in the municipality of a nearer seat.
   * @param {Exclude<PointAnswer, null|{error: string}>} question
   *     Municipality and what to do with each answer.
   * @return {void}
   */
  const ask = ({nearer, onChange, onStay}) => {
    actions.hidden = true;
    const change = {type: 'button', class: 'primary', onclick: onChange};
    const stay = {type: 'button', class: 'link-button', onclick: onStay};
    answer.replaceChildren(
      h('p', {}, h('strong', {}, PLOT.nearer(nearer))),
      h('button', change, PLOT.changeTo(nearer)),
      h('button', stay, PLOT.stayIn(municipality)),
    );
  };

  /**
   * Check the fields and send the point.
   * @param {Event} event Submission of the form.
   * @return {Promise<void>} Resolves when there is an answer.
   */
  const submit = async (event) => {
    event.preventDefault();
    for (const {input} of [coordinates, elevation]) {
      input.removeAttribute('aria-invalid');
    }
    error.textContent = '';
    const point = parseCoordinates(coordinates.input.value);
    if (!point) {
      reject(PLOT.invalidCoordinates, coordinates.input);
      return;
    }
    const typed = elevation.input.value.trim();
    const meters = typed ? parseElevation(typed) : null;
    if (Number.isNaN(meters)) {
      reject(PLOT.invalidElevation(MAX_ELEVATION_M), elevation.input);
      return;
    }
    const result = await onPoint(point, meters);
    if (!result) return;
    if ('error' in result) reject(result.error, coordinates.input);
    else ask(result);
  };

  // Start again with another point: the question is about the one that was
  // sent.
  for (const {input} of [coordinates, elevation]) {
    input.addEventListener('input', () => {
      actions.hidden = false;
      answer.replaceChildren();
    });
  }
  return [
    h('p', {class: 'soft'}, PLOT.intro),
    h(
      'form',
      {class: 'stack', novalidate: '', onsubmit: submit},
      coordinates.node,
      elevation.node,
      error,
      actions,
      answer,
    ),
  ];
}

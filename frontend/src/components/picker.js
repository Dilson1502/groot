/**
 * @fileoverview List to choose a municipality: by name, or first the department
 * and then the municipality.
 */

import {titleCase} from '../i18n/format.js';
import {messages} from '../i18n/index.js';
import {
  groupByDepartment,
  searchMunicipalities,
} from '../services/municipality_list.js';
import {h} from './dom.js';
import {icon, levelBars} from './marks.js';

/** @import {Crop, Municipality} from '../types.js' */

/**
 * @typedef {object} PickerOptions
 * @property {Municipality[]} municipalities The ones that can be chosen.
 * @property {Crop} crop Crop whose levels are shown.
 * @property {string|null} department Department to open, or null to list them
 *     all.
 * @property {boolean} focusSearch Whether to start typing at once.
 * @property {(municipality: Municipality) => void} onPick Receives the chosen
 *     one.
 */

/**
 * Creates an entry of the list.
 * @param {string} name Name.
 * @param {Array<Node|string|null>} detail What goes at the end.
 * @param {() => void} onclick What to do when it is chosen.
 * @return {HTMLElement} The entry.
 */
function entry(name, detail, onclick) {
  return h(
    'li',
    {},
    h(
      'button',
      {type: 'button', onclick},
      h('span', {}, name),
      h('span', {class: 'entry-detail'}, detail),
    ),
  );
}

/**
 * Creates the content of the panel to choose a municipality.
 * @param {PickerOptions} options Municipalities and events.
 * @return {Node[]} The search field and the list.
 */
export function picker(options) {
  const {municipalities, crop, onPick} = options;
  const groups = groupByDepartment(municipalities);
  let department = groups.has(options.department ?? '')
    ? options.department
    : null;
  const list = h('ul', {class: 'entries'});
  const empty = h('p', {class: 'soft', role: 'status'});
  const back = h(
    'button',
    {type: 'button', class: 'link-button', onclick: () => open(null)},
    icon('back'),
    messages.PICKER.departments,
  );
  const search = /** @type {HTMLInputElement} */ (
    h('input', {
      'type': 'search',
      'class': 'search',
      'autocomplete': 'off',
      'placeholder': messages.PICKER.search,
      'aria-label': messages.PICKER.search,
      'autofocus': options.focusSearch ? '' : null,
      'oninput': () => draw(),
      'onkeydown': (/** @type {KeyboardEvent} */ event) => confirm(event),
    })
  );

  /**
   * Creates the entry of a municipality.
   * @param {Municipality} municipality Municipality.
   * @param {boolean} withDepartment Whether to tell its department.
   * @return {HTMLElement} The entry.
   */
  const municipalityEntry = (municipality, withDepartment) => {
    const level = municipality.zone_classes[crop];
    const detail = [
      withDepartment ? titleCase(municipality.department) : null,
      ...(level
        ? [
            levelBars(level),
            h('span', {class: 'hidden-text'}, messages.LEVEL.name[level]),
          ]
        : []),
    ];
    return entry(titleCase(municipality.name), detail, () =>
      onPick(municipality),
    );
  };

  /**
   * Draws the entries that fit what is typed and the open department.
   * @return {void}
   */
  const draw = () => {
    const isSearch = search.value.trim() !== '';
    let entries;
    if (isSearch) {
      const found = searchMunicipalities(municipalities, search.value);
      entries = found.map((m) => municipalityEntry(m, true));
    } else if (department) {
      const inside = groups.get(department) ?? [];
      entries = inside.map((m) => municipalityEntry(m, false));
    } else {
      entries = [...groups].map(([name, inside]) =>
        entry(titleCase(name), [String(inside.length)], () => open(name)),
      );
    }
    back.hidden = isSearch || !department;
    list.replaceChildren(...entries);
    empty.textContent = entries.length ? '' : messages.PICKER.none;
  };

  /**
   * Opens a department, or the list of all of them.
   * @param {string|null} name Department, or null.
   * @return {void}
   */
  const open = (name) => {
    department = name;
    draw();
    // The button that was pressed is gone: the keyboard goes on from the list.
    list.querySelector('button')?.focus();
  };

  /**
   * Chooses the only result with Enter, or goes to the first of several.
   * @param {KeyboardEvent} event Key pressed in the search field.
   * @return {void}
   */
  const confirm = (event) => {
    if (event.key !== 'Enter' || search.value.trim() === '') return;
    event.preventDefault();
    const found = list.querySelectorAll('button');
    if (found.length === 1) found[0].click();
    else found[0]?.focus();
  };

  draw();
  return [search, back, list, empty];
}

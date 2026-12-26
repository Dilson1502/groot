/**
 * @fileoverview Comparison of the municipalities of one crop.
 */

import {titleCase} from '../i18n/format.js';
import {messages} from '../i18n/index.js';
import {rangeOverlap} from '../services/summaries.js';
import {createScale, highestValue} from './chart_scale.js';
import {comparisonPainter, slotSample} from './comparison_chart.js';
import {comparisonSheet} from './detail_sheets.js';
import {h} from './dom.js';
import {icon, levelBars} from './marks.js';
import {YearChart, yearButtons, yearState} from './year_chart.js';

/** @import {Assessment, Crop, Metadata, SheetContent} from '../types.js' */

/** @typedef {{slot: number, assessment: Assessment}} Entry */

/**
 * @typedef {object} ComparisonActions
 * @property {(() => void)|null} onAdd Opens the list to add a municipality, or
 *     null when there is no room.
 * @property {(content: SheetContent) => void} onDetails Shows some details.
 * @property {(code: string) => void} onOpen Shows the result of a municipality.
 * @property {(code: string) => void} onRemove Takes a municipality out.
 */

/**
 * Draws a range, or a single yield, on the same scale as the others.
 * @param {number} low Lower end.
 * @param {number} high Upper end.
 * @param {number|null} center Central value, or null for a single yield.
 * @param {number} highest End of the scale.
 * @return {HTMLElement} The bar.
 */
function rangeBar(low, high, center, highest) {
  /**
   * Places a yield.
   * @param {number} value Yield.
   * @return {string} Percentage of the width.
   */
  const at = (value) => `${(value / highest) * 100}%`;
  const width = center === null ? '6px' : at(high - low);
  return h(
    'span',
    {'class': 'range-bar', 'aria-hidden': 'true'},
    h('span', {class: 'range', style: `left:${at(low)};width:${width}`}),
    center === null
      ? null
      : h('span', {class: 'center', style: `left:${at(center)}`}),
  );
}

/**
 * Shows a municipality in the year on view.
 * @param {Entry} entry Color and data.
 * @param {number} year Year on view.
 * @param {number} highest End of the scale of the bars.
 * @param {Metadata} metadata Validation results.
 * @return {Node[]} Figures, bar and accuracy. The first one is the figure.
 */
function yearFigures({assessment}, year, highest, metadata) {
  const {FORECAST, LEVEL} = messages;
  const next = assessment.forecast.find((values) => values.year === year);
  const past = assessment.crop_record?.history.find((r) => r.year === year);
  const known = past?.yield_t_ha ?? null;
  const test = metadata.crops[assessment.crop].forecast?.years.find(
    (values) => values.year === year,
  );
  let text = messages.NO_DATA;
  let bar = h('span', {'class': 'range-bar', 'aria-hidden': 'true'});
  if (next) {
    const {low_t_ha: low, high_t_ha: high, yield_t_ha: center} = next;
    text = messages.formatRange(low, high);
    bar = rangeBar(low, high, center, highest);
  } else if (known !== null) {
    text = messages.formatNumber(known, 2);
    bar = rangeBar(known, known, null, highest);
  }
  const facts = [];
  if (assessment.status === 'classified') {
    const {yield_class: level} = assessment.zone.all;
    facts.push(h('span', {}, levelBars(level), LEVEL.name[level]));
  }
  if (next && test) {
    facts.push(
      h('span', {}, FORECAST.accuracy(test.coverage_pct)),
      h('span', {}, FORECAST.worst(test.worst_coverage_pct)),
    );
  }
  return [
    h('strong', {class: 'compared-value'}, text),
    bar,
    h('p', {class: 'compared-facts'}, facts),
  ];
}

/**
 * Shows the chart and the figures of the municipalities.
 * @param {Entry[]} entries Colors and data; at least one.
 * @param {Crop} crop Crop.
 * @param {Metadata} metadata Validation results and years.
 * @param {ComparisonActions} actions What to do with the buttons.
 * @return {Node[]} Chart, title and list.
 */
function comparison(entries, crop, metadata, actions) {
  const {COMPARISON, FORECAST} = messages;
  const longest = entries
    .map(({assessment}) => assessment.forecast)
    .reduce((a, b) => (b.length > a.length ? b : a));
  const ahead = longest.length;
  const highest = Math.max(
    ...entries.map(({assessment}) =>
      highestValue(assessment.crop_record?.history ?? [], assessment.forecast),
    ),
  );
  // The bars end where the chart does, so that both look alike.
  const size = {width: 1, height: 1};
  const end = createScale(size, metadata, ahead, highest).yields.at(-1) ?? 1;
  const title = h('h3', {});
  const verdict = h('p', {'class': 'soft', 'aria-live': 'polite'});
  const items = entries.map((entry) => {
    const {code, name, department} = entry.assessment.municipality;
    const figures = h('div', {class: 'compared-figures'});
    const place = titleCase(name);
    const node = h(
      'li',
      {class: `card compared slot-${entry.slot}`},
      slotSample(entry.slot),
      h(
        'button',
        {
          type: 'button',
          class: 'compared-name',
          title: titleCase(department),
          onclick: () => actions.onOpen(code),
        },
        place,
      ),
      h(
        'button',
        {
          'type': 'button',
          'class': 'icon-button',
          'aria-label': COMPARISON.remove(place),
          'onclick': () => actions.onRemove(code),
        },
        icon('close'),
      ),
      figures,
    );
    return {entry, node, figures};
  });
  const buttons = yearButtons(
    longest.map((values) => values.year),
    (year) => state.point(year),
  );

  /**
   * Writes the figures of a year.
   * @param {number} year Year.
   * @return {void}
   */
  const write = (year) => {
    const isForecast = year > metadata.last_year;
    title.textContent = isForecast
      ? FORECAST.predicted(year)
      : FORECAST.reported(year);
    const ranges = entries.flatMap(({assessment}) =>
      assessment.forecast.filter((values) => values.year === year),
    );
    verdict.textContent =
      ranges.length > 1 ? COMPARISON.overlap[rangeOverlap(ranges)] : '';
    for (const {entry, figures} of items) {
      figures.replaceChildren(...yearFigures(entry, year, end, metadata));
    }
    buttons.show(year);
  };

  const first = longest[0]?.year ?? metadata.last_year;
  const chart = new YearChart(
    {
      metadata,
      ahead,
      highest,
      label: COMPARISON.chart(crop),
      paint: comparisonPainter(entries, metadata),
      onYear: (year) => state.point(year),
      onLeave: () => state.leave(),
    },
    first,
  );
  const state = yearState(first, metadata.last_year, (year) => {
    write(year);
    chart.show(year);
  });
  write(first);
  const assessments = entries.map(({assessment}) => assessment);
  const details = {
    'type': 'button',
    'class': 'link-button',
    'aria-haspopup': 'dialog',
    'onclick': () => actions.onDetails(comparisonSheet(assessments)),
  };
  return [
    h(
      'section',
      {class: 'card yields'},
      ahead ? buttons.node : null,
      chart.node,
      h('button', details, FORECAST.showTable),
    ),
    h('div', {class: 'compared-title'}, title, verdict),
    h(
      'ul',
      {class: 'compared-list'},
      items.map(({node}) => node),
    ),
  ];
}

/**
 * Shows the comparison of a crop.
 * @param {Entry[]} entries Colors and data.
 * @param {Crop} crop Crop.
 * @param {Metadata} metadata Validation results and years.
 * @param {ComparisonActions} actions What to do with the buttons.
 * @return {Node[]} Content of the section.
 */
export function comparisonView(entries, crop, metadata, actions) {
  const {COMPARISON} = messages;
  const add = {'type': 'button', 'class': 'add', 'aria-haspopup': 'dialog'};
  return [
    ...(entries.length
      ? comparison(entries, crop, metadata, actions)
      : [h('p', {class: 'soft'}, COMPARISON.empty)]),
    actions.onAdd
      ? h('button', {...add, onclick: actions.onAdd}, `+ ${COMPARISON.add}`)
      : h('p', {class: 'soft'}, COMPARISON.full),
  ];
}

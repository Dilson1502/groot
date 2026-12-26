/**
 * @fileoverview Show the comparison of the municipalities of one crop.
 */

import {formatPlaceName, convertToTitleCase} from '../i18n/format.js';
import {messages} from '../i18n/index.js';
import {LIMIT} from '../services/comparison_list.js';
import {compareForecasts, computePercentage} from '../services/summaries.js';
import {createScale, findHighestValue} from './chart_scale.js';
import {createComparisonPainter, drawSlotSample} from './comparison_chart.js';
import {createComparisonSheet, createOddsSheet} from './detail_sheets.js';
import {h} from './dom.js';
import {drawIcon, drawLevelBars} from './marks.js';
import {YearChart, createYearButtons, createYearState} from './year_chart.js';

/**
 * @import {
 *   Assessment, Crop, ForecastYear, Metadata, Outlook, Place, SheetContent,
 * } from '../types.js'
 */

/** @typedef {{slot: number, assessment: Assessment}} Entry */

/** Draw a single yield as a bar of this width. */
const SINGLE_YIELD_WIDTH = '6px';

/**
 * @typedef {object} ComparisonActions
 * @property {(() => void)|null} onAdd Opens the list to add a municipality, or
 *     null when there is no room.
 * @property {(content: SheetContent) => void} onDetails Shows some details.
 * @property {(code: string) => void} onOpen Shows the result of a municipality.
 * @property {(code: string) => void} onRemove Takes a municipality out.
 */

/**
 * Draw a range, or a single yield, on the same scale as the others.
 * @param {number} low Lower end.
 * @param {number} high Upper end.
 * @param {number|null} center Central value, or null for a single yield.
 * @param {number} highest End of the scale.
 * @return {HTMLElement} The bar.
 */
function drawRangeBar(low, high, center, highest) {
  /**
   * Place a yield.
   * @param {number} value Yield.
   * @return {string} Percentage of the width.
   */
  const placeYield = (value) => `${computePercentage(value, highest)}%`;
  const width = center === null ? SINGLE_YIELD_WIDTH : placeYield(high - low);
  return h(
    'span',
    {'class': 'range-bar', 'aria-hidden': 'true'},
    h('span', {
      class: 'range',
      style: `left:${placeYield(low)};width:${width}`,
    }),
    center === null
      ? null
      : h('span', {class: 'center', style: `left:${placeYield(center)}`}),
  );
}

/**
 * Show a municipality in the year on view.
 * @param {Entry} entry Color and data.
 * @param {number} year Year on view.
 * @param {number} highest End of the scale of the bars.
 * @param {Metadata} metadata Validation results.
 * @return {Node[]} Figures, bar and accuracy. The first one is the figure.
 */
function createYearFigures({assessment}, year, highest, metadata) {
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
    bar = drawRangeBar(low, high, center, highest);
  } else if (known !== null) {
    text = messages.formatNumber(known, 2);
    bar = drawRangeBar(known, known, null, highest);
  }
  const facts = [];
  if (assessment.status === 'classified') {
    const {yield_class: level} = assessment.zone.all;
    facts.push(h('span', {}, drawLevelBars(level), LEVEL.name[level]));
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
 * Name the municipalities, with their department when two are called the same.
 * @param {Place[]} places Municipalities.
 * @return {string[]} Their names.
 */
function chooseDistinctNames(places) {
  return places.map((place) =>
    places.filter(({name}) => name === place.name).length > 1
      ? formatPlaceName(place)
      : convertToTitleCase(place.name),
  );
}

/**
 * Write what can be said about the municipalities.
 * @param {Outlook} outlook Result of `compareForecasts`.
 * @return {Node[]} One paragraph per statement.
 */
function writeOutlook({favorite, safest, highest}) {
  const {COMPARISON} = messages;
  const lines = [];
  if (favorite) {
    const {first, second, isTied, times} = favorite;
    const text = isTied
      ? COMPARISON.tied(first, second)
      : COMPARISON.favorite(first, second, times);
    lines.push(h('p', {class: 'outlook-main'}, text));
  }
  if (safest && safest.name === highest?.name) {
    return [...lines, h('p', {}, COMPARISON.bestLimits(safest.name))];
  }
  if (safest) {
    lines.push(h('p', {}, COMPARISON.safest(safest.name, safest.value)));
  }
  if (highest) {
    lines.push(h('p', {}, COMPARISON.highest(highest.name, highest.value)));
  }
  return lines;
}

/**
 * Order the municipalities by the central value of a year, when the test shows
 * that it tells which would yield more.
 * @template {{entry: Entry}} T
 * @param {T[]} items Municipalities, in the order in which they were added.
 * @param {number} year Year on view.
 * @param {ForecastYear|undefined} test Test of the year.
 * @return {T[]} The same ones. Those without forecast go last.
 */
function sortByForecast(items, year, test) {
  if (!test?.comparison?.favorite_supported) return items;
  /**
   * Find the central value of a municipality.
   * @param {T} item Municipality.
   * @return {number} The value, or -1 without forecast.
   */
  const findCenter = ({entry}) =>
    entry.assessment.forecast.find((values) => values.year === year)
      ?.yield_t_ha ?? -1;
  return [...items].sort((a, b) => findCenter(b) - findCenter(a));
}

/**
 * Show the chart and the figures of the municipalities.
 * @param {Entry[]} entries Colors and data; at least one.
 * @param {Crop} crop Crop.
 * @param {Metadata} metadata Validation results and years.
 * @param {ComparisonActions} actions What to do with the buttons.
 * @return {Node[]} Chart, title and list.
 */
function createComparison(entries, crop, metadata, actions) {
  const {COMPARISON, FORECAST} = messages;
  const longest = entries
    .map(({assessment}) => assessment.forecast)
    .reduce((a, b) => (b.length > a.length ? b : a));
  const ahead = longest.length;
  const highest = Math.max(
    ...entries.map(({assessment}) =>
      findHighestValue(
        assessment.crop_record?.history ?? [],
        assessment.forecast,
      ),
    ),
  );
  // End the bars where the chart does, so that both look alike.
  const size = {width: 1, height: 1};
  const end = createScale(size, metadata, ahead, highest).yields.at(-1) ?? 1;
  const title = h('h3', {});
  const outlook = h('div', {'class': 'outlook', 'aria-live': 'polite'});
  const why = h('div', {});
  const list = h('ul', {class: 'compared-list'});
  const names = chooseDistinctNames(
    entries.map(({assessment}) => assessment.municipality),
  );
  const items = entries.map((entry) => {
    const {code, name, department} = entry.assessment.municipality;
    const figures = h('div', {class: 'compared-figures'});
    const place = convertToTitleCase(name);
    const node = h(
      'li',
      {class: `card compared slot-${entry.slot}`},
      drawSlotSample(entry.slot),
      h(
        'button',
        {
          type: 'button',
          class: 'compared-name',
          title: convertToTitleCase(department),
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
        drawIcon('close'),
      ),
      figures,
    );
    return {entry, node, figures};
  });
  const link = {
    'type': 'button',
    'class': 'link-button',
    'aria-haspopup': 'dialog',
  };
  const buttons = createYearButtons(
    longest.map((values) => values.year),
    (year) => state.point(year),
  );

  /**
   * Write the figures of a year.
   * @param {number} year Year.
   * @return {void}
   */
  const write = (year) => {
    const isForecast = year > metadata.last_year;
    title.textContent = isForecast
      ? FORECAST.predicted(year)
      : FORECAST.reported(year);
    const compared = entries.flatMap(({assessment}, i) =>
      assessment.forecast
        .filter((values) => values.year === year)
        .map((forecast) => ({name: names[i], forecast})),
    );
    const test = metadata.crops[crop].forecast?.years.find(
      (values) => values.year === year,
    );
    const comparisonTest = test?.comparison ?? null;
    outlook.replaceChildren(
      ...writeOutlook(compareForecasts(compared, comparisonTest)),
    );
    why.replaceChildren(
      ...(test && comparisonTest && compared.length > 1
        ? [
            h(
              'button',
              {
                ...link,
                onclick: () =>
                  actions.onDetails(
                    createOddsSheet(comparisonTest, test.tested_years),
                  ),
              },
              COMPARISON.why,
            ),
          ]
        : []),
    );
    for (const {entry, figures} of items) {
      figures.replaceChildren(...createYearFigures(entry, year, end, metadata));
    }
    list.replaceChildren(
      ...sortByForecast(items, year, test).map(({node}) => node),
    );
    buttons.show(year);
  };

  const first = longest[0]?.year ?? metadata.last_year;
  const chart = new YearChart(
    {
      metadata,
      ahead,
      highest,
      label: COMPARISON.chart(crop),
      paint: createComparisonPainter(entries, metadata),
      onYear: (year) => state.point(year),
      onLeave: () => state.leave(),
    },
    first,
  );
  const state = createYearState(first, metadata.last_year, (year) => {
    write(year);
    chart.show(year);
  });
  write(first);
  const assessments = entries.map(({assessment}) => assessment);
  const details = {
    ...link,
    onclick: () => actions.onDetails(createComparisonSheet(assessments)),
  };
  return [
    h(
      'section',
      {class: 'card yields'},
      ahead ? buttons.node : null,
      chart.node,
      h('button', details, FORECAST.showTable),
    ),
    h('div', {class: 'compared-title'}, title, outlook, why),
    list,
  ];
}

/**
 * Show the comparison of a crop.
 * @param {Entry[]} entries Colors and data.
 * @param {Crop} crop Crop.
 * @param {Metadata} metadata Validation results and years.
 * @param {ComparisonActions} actions What to do with the buttons.
 * @return {Node[]} Content of the section.
 */
export function createComparisonView(entries, crop, metadata, actions) {
  const {COMPARISON} = messages;
  const add = {'type': 'button', 'class': 'add', 'aria-haspopup': 'dialog'};
  return [
    ...(entries.length
      ? createComparison(entries, crop, metadata, actions)
      : [h('p', {class: 'soft'}, COMPARISON.empty(LIMIT))]),
    actions.onAdd
      ? h('button', {...add, onclick: actions.onAdd}, `+ ${COMPARISON.add}`)
      : h('p', {class: 'soft'}, COMPARISON.full(LIMIT)),
  ];
}

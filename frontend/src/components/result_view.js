/**
 * @fileoverview Result of a municipality: the forecast first, then what is
 * known of the place. Each figure opens its details.
 */

import {titleCase} from '../i18n/format.js';
import {messages} from '../i18n/index.js';
import {
  countOwnYears,
  timesInTen,
  yearlyRainfall,
} from '../services/summaries.js';
import {highestValue} from './chart_scale.js';
import {
  dataSheet,
  elevationSheet,
  levelSheet,
  rainfallSheet,
  reliabilitySheet,
  suitabilitySheet,
  tableSheet,
} from './detail_sheets.js';
import {h} from './dom.js';
import {historyPainter} from './history_chart.js';
import {icon, levelBars, monthBars, ridge, shareBar, tenDots} from './marks.js';
import {YearChart, yearButtons, yearState} from './year_chart.js';

/**
 * @import {
 *   Assessment, Metadata, Municipality, SheetContent, Site,
 * } from '../types.js'
 */

/**
 * @typedef {object} ResultActions
 * @property {(content: SheetContent) => void} onDetails Shows some details.
 * @property {() => void} onPlot Opens the form of the plot.
 * @property {() => void} onCompare Goes to the comparison with this
 *     municipality in it.
 * @property {boolean} isCompared Whether it is already there.
 */

/**
 * Shows the name of the place and the level of its zone.
 * @param {Assessment} assessment Answer of the API.
 * @param {Site} site Place in use.
 * @param {Metadata} metadata Validation results and years.
 * @param {ResultActions} actions What to do with the buttons.
 * @return {HTMLElement} The heading.
 */
function heading(assessment, site, metadata, {onDetails, onPlot}) {
  const {LEVEL, PLOT} = messages;
  const {municipality, status, crop} = assessment;
  const level =
    status === 'classified' ? assessment.zone.all.yield_class : null;
  /** @type {string[]} */
  let [name, detail] = [LEVEL.none, LEVEL.notReliable(crop)];
  if (level) [name, detail] = [LEVEL.name[level], LEVEL.against];
  if (status === 'too_far') [name, detail] = [LEVEL.none, LEVEL.tooFar];
  const place = site.isPlot ? PLOT.ownPoint(site) : PLOT.seat;
  return h(
    'div',
    {class: 'result-heading'},
    h(
      'div',
      {},
      h(
        'h2',
        {id: 'result-title', tabindex: '-1'},
        titleCase(municipality.name),
      ),
      h(
        'button',
        {
          'type': 'button',
          'class': 'place',
          'aria-haspopup': 'dialog',
          'onclick': onPlot,
        },
        icon('pin'),
        `${titleCase(municipality.department)} · ${place}`,
        icon('edit'),
      ),
    ),
    h(
      'button',
      {
        'type': 'button',
        'class': 'level',
        'aria-haspopup': 'dialog',
        'onclick': () => onDetails(levelSheet(assessment, metadata)),
      },
      levelBars(level),
      h('span', {}, h('strong', {}, name), h('span', {class: 'soft'}, detail)),
    ),
  );
}

/**
 * Shows the forecast and the history, with the figures of the year on view.
 * @param {Assessment} assessment Answer of the API.
 * @param {Metadata} metadata Validation results and years.
 * @param {(content: SheetContent) => void} onDetails Shows some details.
 * @return {HTMLElement} The card.
 */
function yieldCard(assessment, metadata, onDetails) {
  const {FORECAST} = messages;
  const {crop, municipality, crop_record: record, forecast} = assessment;
  const history = record?.history ?? [];
  const validation = metadata.crops[crop].forecast;
  const tests = validation?.years ?? [];
  const kicker = h('span', {class: 'kicker'});
  const value = h('strong', {class: 'value'});
  const detail = h('span', {class: 'soft'});
  const accuracy = h('button', {
    'type': 'button',
    'class': 'accuracy',
    'aria-haspopup': 'dialog',
    'onclick': () => validation && onDetails(reliabilitySheet(validation)),
  });
  const buttons = yearButtons(
    forecast.map((values) => values.year),
    (year) => state.point(year),
  );

  /**
   * Writes the figures of a year.
   * @param {number} year Year.
   * @return {void}
   */
  const write = (year) => {
    const next = forecast.find((values) => values.year === year);
    const past = history.find((values) => values.year === year);
    const test = tests.find((values) => values.year === year);
    let text = messages.NO_DATA;
    let note = past ? (messages.DISCARD_REASON[past.flag] ?? '') : '';
    if (next) {
      text = messages.formatRange(next.low_t_ha, next.high_t_ha);
      note = FORECAST.center(next.yield_t_ha);
    } else if (past && past.yield_t_ha !== null) {
      text = messages.formatNumber(past.yield_t_ha, 2);
      note = messages.RECORD_FLAG[past.flag] ?? '';
    }
    kicker.textContent = next
      ? FORECAST.predicted(year)
      : FORECAST.reported(year);
    const unit = text === messages.NO_DATA ? null : h('small', {}, ' t/ha');
    value.replaceChildren(text, unit ?? '');
    detail.textContent = note;
    buttons.show(year);
    if (test) {
      const times = timesInTen(test.coverage_pct);
      accuracy.replaceChildren(
        tenDots(times),
        h('strong', {}, FORECAST.right(times, test.coverage_pct)),
        h('span', {class: 'soft'}, FORECAST.worst(test.worst_coverage_pct)),
      );
    }
  };

  const first = forecast[0]?.year ?? metadata.last_year;
  const chart = new YearChart(
    {
      metadata,
      ahead: forecast.length,
      highest: highestValue(history, forecast),
      label: FORECAST.chart(crop, municipality),
      paint: historyPainter(history, forecast, metadata),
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
  const isCopied = history.at(-1)?.flag === 'copied';
  return h(
    'section',
    {class: 'card yields'},
    h(
      'div',
      {class: 'figures'},
      h(
        'p',
        {'class': 'readout', 'aria-live': 'polite'},
        kicker,
        value,
        detail,
      ),
      forecast.length ? accuracy : null,
    ),
    forecast.length
      ? buttons.node
      : h('p', {class: 'soft'}, FORECAST.missing(metadata.last_year + 1)),
    chart.node,
    forecast.length && isCopied
      ? h('p', {class: 'soft'}, FORECAST.copied)
      : null,
    h(
      'div',
      {class: 'card-foot'},
      h('p', {class: 'soft'}, FORECAST.average),
      h(
        'button',
        {
          'type': 'button',
          'class': 'link-button',
          'aria-haspopup': 'dialog',
          'onclick': () => onDetails(tableSheet(assessment)),
        },
        FORECAST.showTable,
      ),
    ),
  );
}

/**
 * Creates a button with a figure that opens its details.
 * @param {string} title What the figure is.
 * @param {string} value Figure.
 * @param {string} unit What goes under it.
 * @param {Node|null} drawing Small drawing.
 * @param {(() => void)|null} onclick Shows the details, or null without any.
 * @return {HTMLElement} The tile.
 */
function tile(title, value, unit, drawing, onclick) {
  const attributes = {
    'type': 'button',
    'class': 'tile',
    'aria-haspopup': 'dialog',
    'disabled': onclick ? null : '',
    'onclick': onclick ?? (() => {}),
  };
  return h(
    'button',
    attributes,
    h('span', {class: 'tile-title'}, title),
    h('strong', {}, value),
    drawing,
    h('span', {class: 'soft'}, unit),
  );
}

/**
 * Shows what is known of the place in four figures.
 * @param {Assessment} assessment Answer of the API.
 * @param {Site} site Place in use.
 * @param {Metadata} metadata Validation results and years.
 * @param {(content: SheetContent) => void} onDetails Shows some details.
 * @return {HTMLElement} The tiles.
 */
function tiles(assessment, site, metadata, onDetails) {
  const {DATA, ELEVATION, NO_DATA, RAINFALL, SUITABILITY_SHEET} = messages;
  const {crop_record: record, monthly_rainfall_mm: rainfall} = assessment;
  const shares = record?.suitability_pct;
  const suitable = shares ? shares.high + shares.medium : 0;
  const history = record?.history ?? [];
  const own = countOwnYears(history);
  return h(
    'div',
    {class: 'tiles'},
    tile(
      SUITABILITY_SHEET.title,
      shares ? messages.formatPercent(suitable) : NO_DATA,
      SUITABILITY_SHEET.highOrMedium,
      shares ? shareBar(suitable) : null,
      () => onDetails(suitabilitySheet(assessment)),
    ),
    tile(
      RAINFALL.title,
      rainfall ? RAINFALL.amount(yearlyRainfall(rainfall)) : NO_DATA,
      RAINFALL.yearly,
      rainfall ? monthBars(rainfall) : null,
      rainfall ? () => onDetails(rainfallSheet(rainfall)) : null,
    ),
    tile(
      ELEVATION.title,
      site.elevation === null ? NO_DATA : ELEVATION.meters(site.elevation),
      ELEVATION.aboveSea,
      ridge(),
      () => onDetails(elevationSheet(assessment, site, metadata)),
    ),
    tile(
      DATA.title,
      record ? messages.QUALITY[record.quality] : NO_DATA,
      `${own}/${history.length} ${DATA.ownYears}`,
      shareBar(history.length ? (own / history.length) * 100 : 0, 'track-ink'),
      () => onDetails(dataSheet(assessment, metadata)),
    ),
  );
}

/**
 * Reminds what to do before planting.
 * @return {HTMLElement} The section.
 */
function beforePlanting() {
  const {BEFORE} = messages;
  return h(
    'section',
    {},
    h('h3', {}, BEFORE.title),
    h(
      'ul',
      {class: 'before'},
      h('li', {}, icon('visit'), BEFORE.visit),
      h('li', {}, icon('soil'), BEFORE.soil),
      h('li', {}, icon('legal'), BEFORE.legal),
    ),
  );
}

/**
 * Shows the complete result of a municipality.
 * @param {Assessment} assessment Answer of the API.
 * @param {Site} site Place in use.
 * @param {Metadata} metadata Validation results and years.
 * @param {ResultActions} actions What to do with the buttons.
 * @return {Node[]} Content of the section.
 */
export function resultView(assessment, site, metadata, actions) {
  const {COMPARISON} = messages;
  const compare = {
    type: 'button',
    class: 'primary',
    onclick: actions.onCompare,
  };
  return [
    heading(assessment, site, metadata, actions),
    yieldCard(assessment, metadata, actions.onDetails),
    h(
      'button',
      compare,
      icon('lines'),
      actions.isCompared ? COMPARISON.see : COMPARISON.start,
    ),
    tiles(assessment, site, metadata, actions.onDetails),
    beforePlanting(),
  ];
}

/**
 * Tells that the municipality has no records of the crop.
 * @param {Municipality} municipality Chosen municipality.
 * @param {string} text Explanation.
 * @param {() => void} onSearch Opens the list of municipalities.
 * @return {Node[]} Content of the section.
 */
export function missingView(municipality, text, onSearch) {
  const button = {type: 'button', class: 'primary', onclick: onSearch};
  return [
    h('h2', {id: 'result-title', tabindex: '-1'}, titleCase(municipality.name)),
    h('p', {}, text),
    h('button', button, icon('search'), messages.PICKER.another),
  ];
}

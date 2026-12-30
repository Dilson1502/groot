/**
 * @fileoverview Show the result of a municipality: the forecast first, then
 * what is known of the place. Each figure opens its details.
 */

import {convertToTitleCase} from '../i18n/format.js';
import {messages} from '../i18n/index.js';
import {
  computePercentage,
  countOwnYears,
  convertToTimesInTen,
  sumYearlyRainfall,
} from '../services/summaries.js';
import {findHighestValue} from './chart_scale.js';
import {
  createDataSheet,
  createElevationSheet,
  createLevelSheet,
  createRainfallSheet,
  createReliabilitySheet,
  createSuitabilitySheet,
  createTableSheet,
} from './detail_sheets.js';
import {h} from './dom.js';
import {createHistoryPainter} from './history_chart.js';
import {
  drawIcon,
  drawLevelBars,
  drawMonthBars,
  drawRidge,
  drawShareBar,
  drawTenDots,
} from './marks.js';
import {createProfitButton} from './profit_sheet.js';
import {YearChart, createYearButtons, createYearState} from './year_chart.js';

/**
 * @import {
 *   Assessment, ForecastYear, Metadata, Municipality, ProfitDrafts,
 *   SheetContent, Site, YieldForecast,
 * } from '../types.js'
 */

/**
 * @typedef {object} ResultActions
 * @property {(content: SheetContent) => void} onDetails Shows some details.
 * @property {() => void} onPlot Opens the form of the plot.
 * @property {(forecast: YieldForecast, test: ForecastYear,
 *     onChange: () => void) => void} onProfit Opens the calculator for a year,
 *     and reports when its figures change.
 * @property {ProfitDrafts} drafts Figures of the calculator.
 * @property {() => void} onCompare Goes to the comparison with this
 *     municipality in it.
 * @property {boolean} isCompared Whether it is already there.
 */

/**
 * Show the name of the place and the level of its zone.
 * @param {Assessment} assessment Answer of the API.
 * @param {Site} site Place in use.
 * @param {Metadata} metadata Validation results and years.
 * @param {ResultActions} actions What to do with the buttons.
 * @return {HTMLElement} The heading.
 */
function createHeading(assessment, site, metadata, {onDetails, onPlot}) {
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
        convertToTitleCase(municipality.name),
      ),
      h(
        'button',
        {
          'type': 'button',
          'class': 'place',
          'aria-haspopup': 'dialog',
          'onclick': onPlot,
        },
        drawIcon('pin'),
        `${convertToTitleCase(municipality.department)} · ${place}`,
        drawIcon('edit'),
      ),
    ),
    h(
      'button',
      {
        'type': 'button',
        'class': 'level',
        'aria-haspopup': 'dialog',
        'onclick': () => onDetails(createLevelSheet(assessment, metadata)),
      },
      drawLevelBars(level),
      h('span', {}, h('strong', {}, name), h('span', {class: 'soft'}, detail)),
    ),
  );
}

/**
 * Show the forecast and the history, with the figures of the year on view.
 * @param {Assessment} assessment Answer of the API.
 * @param {Metadata} metadata Validation results and years.
 * @param {ResultActions} actions What to do with the buttons.
 * @return {HTMLElement[]} The card and, if there is a forecast, the button of
 *     the calculator, which uses the predicted year on view.
 */
function createYieldCard(assessment, metadata, actions) {
  const {onDetails, onProfit, drafts} = actions;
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
    'onclick': () =>
      validation && onDetails(createReliabilitySheet(validation)),
  });
  const buttons = createYearButtons(
    forecast.map((values) => values.year),
    (year) => state.point(year),
  );
  const calculator = createProfitButton(
    assessment,
    drafts,
    (values, onChange) => {
      const test = tests.find(({year}) => year === values.year);
      if (test) onProfit(values, test, onChange);
    },
  );

  /**
   * Write the figures of a year.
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
      calculator.show(next);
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
      const times = convertToTimesInTen(test.coverage_pct);
      accuracy.replaceChildren(
        drawTenDots(times),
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
      highest: findHighestValue(history, forecast),
      label: FORECAST.chart(crop, municipality),
      paint: createHistoryPainter(history, forecast, metadata),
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
  const isCopied = history.at(-1)?.flag === 'copied';
  const card = h(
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
          'onclick': () => onDetails(createTableSheet(assessment)),
        },
        FORECAST.showTable,
      ),
    ),
  );
  // Never estimate a profit without telling how reliable the forecast is.
  const hasTests = forecast.every(({year}) =>
    tests.some((test) => test.year === year),
  );
  return forecast.length && hasTests ? [card, calculator.node] : [card];
}

/**
 * Create a button with a figure that opens its details.
 * @param {string} title What the figure is.
 * @param {string} value Figure.
 * @param {string} unit What goes under it.
 * @param {Node|null} drawing Small drawing.
 * @param {(() => void)|null} onclick Shows the details, or null without any.
 * @return {HTMLElement} The tile.
 */
function createTile(title, value, unit, drawing, onclick) {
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
 * Show what is known of the place in four figures.
 * @param {Assessment} assessment Answer of the API.
 * @param {Site} site Place in use.
 * @param {Metadata} metadata Validation results and years.
 * @param {(content: SheetContent) => void} onDetails Shows some details.
 * @return {HTMLElement} The tiles.
 */
function createTiles(assessment, site, metadata, onDetails) {
  const {DATA, ELEVATION, NO_DATA, RAINFALL, SUITABILITY_SHEET} = messages;
  const {crop_record: record, monthly_rainfall_mm: rainfall} = assessment;
  const shares = record?.suitability_pct;
  const suitable = shares ? shares.high + shares.medium : 0;
  const history = record?.history ?? [];
  const own = countOwnYears(history);
  return h(
    'div',
    {class: 'tiles'},
    createTile(
      SUITABILITY_SHEET.title,
      shares ? messages.formatPercent(suitable) : NO_DATA,
      SUITABILITY_SHEET.highOrMedium,
      shares ? drawShareBar(suitable) : null,
      () => onDetails(createSuitabilitySheet(assessment)),
    ),
    createTile(
      RAINFALL.title,
      rainfall ? RAINFALL.amount(sumYearlyRainfall(rainfall)) : NO_DATA,
      RAINFALL.yearly,
      rainfall ? drawMonthBars(rainfall) : null,
      rainfall ? () => onDetails(createRainfallSheet(rainfall)) : null,
    ),
    createTile(
      ELEVATION.title,
      site.elevation === null ? NO_DATA : ELEVATION.meters(site.elevation),
      ELEVATION.aboveSea,
      drawRidge(),
      () => onDetails(createElevationSheet(assessment, site, metadata)),
    ),
    createTile(
      DATA.title,
      record ? messages.QUALITY[record.quality] : NO_DATA,
      `${own}/${history.length} ${DATA.ownYears}`,
      drawShareBar(
        history.length ? computePercentage(own, history.length) : 0,
        'track-ink',
      ),
      () => onDetails(createDataSheet(assessment, metadata)),
    ),
  );
}

/**
 * Remind what to do before planting.
 * @return {HTMLElement} The section.
 */
function createReminders() {
  const {BEFORE} = messages;
  return h(
    'section',
    {},
    h('h3', {}, BEFORE.title),
    h(
      'ul',
      {class: 'before'},
      h('li', {}, drawIcon('visit'), BEFORE.visit),
      h('li', {}, drawIcon('soil'), BEFORE.soil),
      h('li', {}, drawIcon('legal'), BEFORE.legal),
    ),
  );
}

/**
 * Show the complete result of a municipality.
 * @param {Assessment} assessment Answer of the API.
 * @param {Site} site Place in use.
 * @param {Metadata} metadata Validation results and years.
 * @param {ResultActions} actions What to do with the buttons.
 * @return {Node[]} Content of the section.
 */
export function createResultView(assessment, site, metadata, actions) {
  const {COMPARISON} = messages;
  const compare = {
    type: 'button',
    class: 'primary outlined',
    onclick: actions.onCompare,
  };
  return [
    createHeading(assessment, site, metadata, actions),
    ...createYieldCard(assessment, metadata, actions),
    h(
      'button',
      compare,
      drawIcon('lines'),
      actions.isCompared ? COMPARISON.see : COMPARISON.start,
    ),
    createTiles(assessment, site, metadata, actions.onDetails),
    createReminders(),
  ];
}

/**
 * Tell that the municipality has no records of the crop.
 * @param {Municipality} municipality Chosen municipality.
 * @param {string} text Explanation.
 * @param {() => void} onSearch Opens the list of municipalities.
 * @return {Node[]} Content of the section.
 */
export function createMissingView(municipality, text, onSearch) {
  const button = {type: 'button', class: 'primary', onclick: onSearch};
  return [
    h(
      'h2',
      {id: 'result-title', tabindex: '-1'},
      convertToTitleCase(municipality.name),
    ),
    h('p', {}, text),
    h('button', button, drawIcon('search'), messages.PICKER.another),
  ];
}

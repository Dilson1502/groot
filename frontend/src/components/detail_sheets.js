/**
 * @fileoverview Details of each figure of the result. They open in a panel, so
 * that the page only shows the essential.
 */

import {titleCase} from '../i18n/format.js';
import {messages} from '../i18n/index.js';
import {
  countOwnYears,
  periodLabels,
  PERIODS,
  yearlyRainfall,
} from '../services/summaries.js';
import {h, table} from './dom.js';
import {shareBar} from './marks.js';

/**
 * @import {
 *   Assessment, ClassifiedAssessment, ComparisonTest, ForecastValidation,
 *   Metadata, SheetContent, Site, SuitabilityClass,
 * } from '../types.js'
 */

const UPRA_URL = 'https://sipra.upra.gov.co/nacional';

/**
 * Creates a paragraph.
 * @param {string} text Text.
 * @param {string|null} [style] Class.
 * @return {HTMLElement} The paragraph.
 */
function paragraph(text, style = null) {
  return h('p', {class: style}, text);
}

/**
 * Creates a table that can be scrolled sideways.
 * @param {string[]} headers Titles of the columns.
 * @param {string[][]} rows Cells.
 * @param {string} [style] Extra class.
 * @return {HTMLElement} The table.
 */
function scrollingTable(headers, rows, style = '') {
  const box = {class: `table-scroll ${style}`, tabindex: '0'};
  return h('div', box, table(headers, rows));
}

/**
 * Explains the class of a zone, with its figures by period.
 * @param {ClassifiedAssessment} assessment Answer of the API.
 * @param {Metadata} metadata Validation results and years.
 * @return {Node[]} The explanation.
 */
function classifiedLevel({zone, crop}, metadata) {
  const {LEVEL} = messages;
  const labels = periodLabels(metadata);
  const rows = PERIODS.flatMap((period) => {
    const values = zone[period];
    return values ? [LEVEL.periodRow(labels[period], values)] : [];
  });
  const [before, after] = PERIODS.map((period) => zone[period]?.yield_class);
  const year = metadata.last_year_old_series + 1;
  return [
    paragraph(LEVEL.usualRange(metadata.neighbors, crop, zone.all)),
    scrollingTable(LEVEL.periodHeaders, rows),
    ...(before && after && before !== after
      ? [paragraph(LEVEL.classChanged(before, after, labels, year), 'soft')]
      : []),
    paragraph(LEVEL.moderate, 'soft'),
  ];
}

/**
 * Explains the level of the zone, or why there is none.
 * @param {Assessment} assessment Answer of the API.
 * @param {Metadata} metadata Validation results and years.
 * @return {SheetContent} The details.
 */
export function levelSheet(assessment, metadata) {
  const {LEVEL} = messages;
  const {status, crop, nearest_with_crop: nearest} = assessment;
  let content;
  if (status === 'classified') {
    content = classifiedLevel(assessment, metadata);
  } else if (status === 'too_far') {
    const {max_distance_km: limit} = metadata;
    content = [paragraph(LEVEL.tooFarDetail(crop, nearest, limit))];
  } else {
    content = [paragraph(LEVEL.notSupportedDetail(crop))];
  }
  return {title: LEVEL.title, content};
}

/**
 * Tells how often the forecast of each year was right in past years.
 * @param {ForecastValidation} validation Test of the forecast.
 * @return {SheetContent} The details.
 */
export function reliabilitySheet(validation) {
  const {RELIABILITY} = messages;
  const years = validation.years.map((test) =>
    h(
      'section',
      {class: 'reliability'},
      h('h3', {}, String(test.year)),
      h('span', {}, RELIABILITY.all(test.tested_years)),
      shareBar(test.coverage_pct),
      h('strong', {}, messages.formatPercent(test.coverage_pct)),
      h('span', {}, RELIABILITY.worst(test.worst_year)),
      shareBar(test.worst_coverage_pct, 'track-soft'),
      h('strong', {}, messages.formatPercent(test.worst_coverage_pct)),
    ),
  );
  return {
    title: RELIABILITY.title,
    content: [
      paragraph(RELIABILITY.intro, 'soft'),
      ...years,
      h('p', {}, h('strong', {}, RELIABILITY.center(validation))),
      paragraph(RELIABILITY.yearsAhead, 'soft'),
    ],
  };
}

/**
 * Shows the official suitability of the municipality.
 * @param {Assessment} assessment Answer of the API.
 * @return {SheetContent} The details.
 */
export function suitabilitySheet({crop_record: record}) {
  const {SUITABILITY, SUITABILITY_SHEET} = messages;
  const shares = record?.suitability_pct;
  const classes = /** @type {SuitabilityClass[]} */ (Object.keys(SUITABILITY));
  const link = {href: UPRA_URL, target: '_blank', rel: 'noopener'};
  const items = shares
    ? classes.map((key) =>
        h(
          'li',
          {},
          h('span', {}, SUITABILITY[key]),
          shareBar(shares[key]),
          h('strong', {}, messages.formatPercent(shares[key])),
        ),
      )
    : [];
  return {
    title: SUITABILITY_SHEET.title,
    content: [
      ...(shares ? [h('ul', {class: 'shares'}, items)] : []),
      paragraph(
        shares ? SUITABILITY_SHEET.intro : SUITABILITY_SHEET.missing,
        'soft',
      ),
      h('p', {}, h('a', link, SUITABILITY_SHEET.link)),
    ],
  };
}

/**
 * Shows the mean rainfall of each month.
 * @param {number[]} rainfall Twelve values in millimeters.
 * @return {SheetContent} The details.
 */
export function rainfallSheet(rainfall) {
  const {RAINFALL} = messages;
  const highest = Math.max(...rainfall, 1);
  const months = rainfall.map((value, i) => {
    const height = `height:${(value / highest) * 100}%`;
    return h(
      'li',
      {},
      h('span', {class: 'month-value'}, messages.formatNumber(value)),
      h(
        'span',
        {'class': 'month-bar', 'aria-hidden': 'true'},
        h('span', {style: height}),
      ),
      h('abbr', {title: RAINFALL.months[i]}, RAINFALL.months[i][0]),
    );
  });
  return {
    title: RAINFALL.title,
    content: [
      h(
        'p',
        {class: 'big'},
        RAINFALL.amount(yearlyRainfall(rainfall)),
        ' ',
        h('small', {}, RAINFALL.yearly),
      ),
      h('ol', {class: 'months'}, months),
      paragraph(RAINFALL.source, 'soft'),
    ],
  };
}

/**
 * Compares the elevation in use with the neighbors and tells the trend of the
 * temperature.
 * @param {Assessment} assessment Answer of the API.
 * @param {Site} site Place in use.
 * @param {Metadata} metadata Years covered by the climate.
 * @return {SheetContent} The details.
 */
export function elevationSheet(assessment, site, metadata) {
  const {ELEVATION} = messages;
  const {neighbor_elevation: range, warming} = assessment;
  const {elevation, isPlot} = site;
  const content = [];
  if (elevation !== null) {
    content.push(
      paragraph(ELEVATION.meters(elevation), 'big'),
      paragraph(isPlot ? ELEVATION.ofPlot : ELEVATION.ofSeat, 'soft'),
    );
  } else {
    content.push(paragraph(isPlot ? ELEVATION.noPlot : ELEVATION.noSeat));
  }
  if (range) {
    content.push(paragraph(ELEVATION.neighbors(range)));
    if (isPlot && elevation !== null) {
      content.push(paragraph(ELEVATION.comparison(elevation, range)));
    }
  }
  if (warming) {
    content.push(
      paragraph(ELEVATION.warming(warming, metadata)),
      paragraph(ELEVATION.notAProjection, 'soft'),
    );
  }
  return {title: ELEVATION.title, content};
}

/**
 * Explains the quality of the history.
 * @param {Assessment} assessment Answer of the API.
 * @param {Metadata} metadata Years covered by the data.
 * @return {SheetContent} The details.
 */
export function dataSheet({crop_record: record}, metadata) {
  const {DATA} = messages;
  const history = record?.history ?? [];
  const own = countOwnYears(history);
  return {
    title: DATA.title,
    content: [
      h(
        'p',
        {class: 'big'},
        `${own}/${history.length} `,
        h('small', {}, DATA.ownYears),
      ),
      ...(record ? [paragraph(DATA.quality(record.quality))] : []),
      paragraph(DATA.flags, 'soft'),
      paragraph(DATA.seriesBreak(metadata.last_year_old_series + 1), 'soft'),
    ],
  };
}

/**
 * Lists the yields and the limits of the compared municipalities by year, from
 * the last one to the first.
 * @param {Assessment[]} assessments Answers of the API.
 * @return {SheetContent} The table.
 */
export function comparisonSheet(assessments) {
  const {NO_DATA, TABLE} = messages;
  const columns = assessments.map(({crop_record: record, forecast}) => {
    /** @type {Map<number, string>} */
    const cells = new Map();
    for (const {year, yield_t_ha: value} of record?.history ?? []) {
      if (value !== null) cells.set(year, messages.formatNumber(value, 2));
    }
    for (const {year, low_t_ha: low, high_t_ha: high} of forecast) {
      cells.set(year, messages.formatRange(low, high));
    }
    return cells;
  });
  const years = new Set(columns.flatMap((cells) => [...cells.keys()]));
  const rows = [...years]
    .sort((a, b) => b - a)
    .map((year) => [
      String(year),
      ...columns.map((cells) => cells.get(year) ?? NO_DATA),
    ]);
  const names = assessments.map((a) => titleCase(a.municipality.name));
  return {
    title: TABLE.title,
    content: [scrollingTable([TABLE.headers[0], ...names], rows, 'ranges')],
  };
}

/**
 * Tells how often the forecast knew which municipality would yield more.
 * @param {ComparisonTest} test Test of the comparison.
 * @param {number} testedYears Past years of the test.
 * @return {SheetContent} The details.
 */
export function oddsSheet(test, testedYears) {
  const {ODDS} = messages;
  const rows = test.odds.map((group, i) => [
    ODDS.gap(group.min_gap_pct, test.odds[i + 1]?.min_gap_pct ?? null),
    messages.formatPercent(group.win_pct),
    messages.formatPercent(group.tie_pct),
  ]);
  return {
    title: ODDS.title,
    content: [
      paragraph(ODDS.intro(testedYears)),
      scrollingTable(ODDS.headers, rows),
      paragraph(ODDS.simpleRule(test)),
      ...(test.favorite_supported ? [] : [paragraph(ODDS.notSupported)]),
      ...(test.floor_supported ? [paragraph(ODDS.floor, 'soft')] : []),
      ...(test.ceiling_supported ? [paragraph(ODDS.ceiling, 'soft')] : []),
    ],
  };
}

/**
 * Lists the forecast and the history, from the last year to the first.
 * @param {Assessment} assessment Answer of the API.
 * @return {SheetContent} The table.
 */
export function tableSheet({crop_record: record, forecast}) {
  const {TABLE} = messages;
  const rows = [
    ...forecast.map((year) => [
      String(year.year),
      messages.formatRange(year.low_t_ha, year.high_t_ha),
      '',
      TABLE.forecast(year),
    ]),
    ...(record?.history ?? []).map(
      ({year, yield_t_ha: value, harvested_ha: area, flag}) => [
        String(year),
        value === null ? messages.NO_DATA : messages.formatNumber(value, 2),
        area === null ? '' : messages.formatNumber(area),
        messages.RECORD_FLAG[flag] ?? messages.DISCARD_REASON[flag] ?? flag,
      ],
    ),
  ];
  rows.sort(([a], [b]) => Number(b) - Number(a));
  return {
    title: TABLE.title,
    content: [scrollingTable(TABLE.headers, rows, 'yearly')],
  };
}

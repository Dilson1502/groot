/**
 * @fileoverview Result of a query: the verdict first, then what is known of the
 * place.
 */

import {messages} from '../i18n/index.js';
import {periodLabels, PERIODS, yearlyRainfall} from '../services/summaries.js';
import {historyChart, rainfallChart} from './charts.js';
import {h, table} from './dom.js';

/**
 * @import {
 *   Assessment, ClassifiedAssessment, ForecastValidation, Metadata, Site, SuitabilityClass,
 * } from '../types.js'
 */

const UPRA_URL = 'https://sipra.upra.gov.co/nacional';
/** Closer than this, the site is the municipal seat itself. */
const SEAT_DISTANCE_KM = 0.5;

/**
 * Shows the class of a zone and the figures behind it.
 * @param {ClassifiedAssessment} assessment Answer of the API.
 * @param {Metadata} metadata Validation results and years.
 * @return {Node[]} Content of the verdict.
 */
function classifiedVerdict({zone, crop}, metadata) {
  const labels = periodLabels(metadata);
  const {yield_class: yieldClass} = zone.all;
  const rows = PERIODS.flatMap((period) => {
    const values = zone[period];
    return values ? [messages.RESULT.periodRow(labels[period], values)] : [];
  });
  const parts = [
    h(
      'p',
      {class: `zone-class zone-${yieldClass}`},
      h('span', {'class': 'swatch', 'aria-hidden': 'true'}),
      messages.RESULT.zone(yieldClass),
    ),
    h('p', {}, messages.RESULT.usualRange(metadata.neighbors, crop, zone.all)),
    h(
      'div',
      {class: 'table-scroll table-tight'},
      table(messages.RESULT.periodHeaders, rows),
    ),
  ];
  const [before, after] = PERIODS.map((period) => zone[period]?.yield_class);
  if (before && after && before !== after) {
    const year = metadata.last_year_old_series + 1;
    const text = messages.RESULT.classChanged(before, after, labels, year);
    parts.push(h('p', {class: 'note'}, text));
  }
  if (!metadata.crops[crop].level_supported) {
    parts.push(h('p', {class: 'note'}, messages.RESULT.levelNotSupported));
  }
  return parts;
}

/**
 * Shows the verdict that fits the status of the assessment.
 * @param {Assessment} assessment Answer of the API.
 * @param {Metadata} metadata Validation results and years.
 * @return {Node[]} Content of the verdict.
 */
function verdict(assessment, metadata) {
  const {status, crop, nearest_with_crop: nearest} = assessment;
  if (status === 'classified') return classifiedVerdict(assessment, metadata);
  const [title, detail] =
    status === 'too_far'
      ? [
          messages.RESULT.tooFar,
          messages.RESULT.tooFarDetail(crop, nearest, metadata.max_distance_km),
        ]
      : [
          messages.RESULT.notSupported(crop),
          messages.RESULT.notSupportedDetail(crop),
        ];
  return [h('p', {class: 'zone-class'}, title), h('p', {}, detail)];
}

/**
 * Shows the official suitability of the municipality.
 * @param {Assessment} assessment Answer of the API.
 * @return {HTMLElement} The card.
 */
function suitabilityCard({municipality, crop_record: record}) {
  const shares = record?.suitability_pct;
  const link = {href: UPRA_URL, target: '_blank', rel: 'noopener'};
  /** @type {Node[]} */
  let content = [h('p', {}, messages.SUITABILITY_CARD.missing)];
  if (shares) {
    const classes = /** @type {SuitabilityClass[]} */ (
      Object.keys(messages.SUITABILITY)
    );
    const items = classes.map((key) =>
      h(
        'li',
        {},
        h('span', {}, messages.SUITABILITY[key]),
        h(
          'span',
          {'class': 'track', 'aria-hidden': 'true'},
          h('span', {class: 'fill', style: `width:${shares[key]}%`}),
        ),
        h('strong', {}, `${messages.formatNumber(shares[key], 1)}%`),
      ),
    );
    content = [
      h('p', {}, messages.SUITABILITY_CARD.intro(municipality)),
      h('ul', {class: 'suitability'}, items),
    ];
  }
  return h(
    'section',
    {class: 'card'},
    h('h3', {}, messages.SUITABILITY_CARD.title),
    content,
    h(
      'p',
      {},
      messages.SUITABILITY_CARD.anyClass,
      h('a', link, messages.SUITABILITY_CARD.link),
      '.',
    ),
  );
}

/**
 * Shows the elevation of the neighboring municipalities and of the plot.
 * @param {Assessment} assessment Answer of the API.
 * @param {number|null} elevation Elevation of the plot.
 * @return {HTMLElement|null} The card, or null without neighbors.
 */
function elevationCard({neighbor_elevation: range}, elevation) {
  if (!range) return null;
  const site =
    elevation === null
      ? null
      : h('p', {}, messages.ELEVATION_CARD.site(elevation, range));
  return h(
    'section',
    {class: 'card'},
    h('h3', {}, messages.ELEVATION_CARD.title),
    h('p', {}, messages.ELEVATION_CARD.neighbors(range)),
    site,
  );
}

/**
 * Shows the rainfall and the temperature trend.
 * @param {Assessment} assessment Answer of the API.
 * @param {Metadata} metadata Years covered by the climate.
 * @return {HTMLElement} The card.
 */
function climateCard(assessment, metadata) {
  const {municipality, monthly_rainfall_mm: rainfall, warming} = assessment;
  /** @type {Node[]} */
  const content = [];
  if (rainfall) {
    const text = messages.CLIMATE_CARD.rainfall(
      municipality,
      yearlyRainfall(rainfall),
    );
    content.push(h('p', {}, text), rainfallChart(rainfall));
  }
  if (warming) {
    content.push(
      h('p', {}, messages.CLIMATE_CARD.warming(warming, metadata)),
      h('p', {class: 'note'}, messages.CLIMATE_CARD.notAProjection),
    );
  }
  const title = h('h3', {}, messages.CLIMATE_CARD.title);
  return h('section', {class: 'card'}, title, content);
}

/**
 * Shows the limits predicted for each year and how often they were right.
 * @param {Assessment} assessment Answer of the API.
 * @param {ForecastValidation|null} validation Test of the forecast.
 * @return {Node[]} Paragraphs that go before the chart.
 */
function forecastSummary(assessment, validation) {
  const {forecast, municipality, crop_record: record} = assessment;
  if (!validation) return [];
  const {years} = validation;
  if (!forecast.length) {
    return [h('p', {}, messages.FORECAST.missing(years[0].year))];
  }
  const rows = forecast.map((values, i) =>
    messages.FORECAST.row(values, years[i]),
  );
  return [
    h('p', {class: 'forecast-range'}, messages.FORECAST.range(forecast[0])),
    h('p', {}, messages.FORECAST.center(forecast[0], municipality)),
    h(
      'div',
      {class: 'table-scroll table-tight'},
      table(messages.FORECAST.headers, rows),
    ),
    ...(record?.history.at(-1)?.flag === 'copied'
      ? [h('p', {class: 'note'}, messages.FORECAST.copied)]
      : []),
  ];
}

/**
 * Explains how far the forecast can be trusted.
 * @param {ForecastValidation} validation Test of the forecast.
 * @return {Node[]} Paragraphs that go after the chart.
 */
function forecastReliability(validation) {
  return [
    h(
      'p',
      {},
      h('strong', {}, messages.FORECAST.reliability),
      messages.FORECAST.coverage(validation),
    ),
    h('p', {}, messages.FORECAST.yearsAhead),
    h('p', {}, messages.FORECAST.againstPreviousYear(validation)),
    h('p', {class: 'note'}, messages.FORECAST.method),
  ];
}

/**
 * Shows the yearly history, the forecast and the quality of the data.
 * @param {Assessment} assessment Answer of the API.
 * @param {Metadata} metadata Years covered by the data.
 * @return {HTMLElement} The card.
 */
function historyCard(assessment, metadata) {
  const {municipality, crop, crop_record: record, forecast} = assessment;
  /** @type {Node[]} */
  let content = [h('p', {}, messages.HISTORY_CARD.missing(crop))];
  if (record?.history.some((r) => r.yield_t_ha !== null)) {
    const title = messages.CHARTS.historyTitle(crop, municipality);
    const changeYear = metadata.last_year_old_series + 1;
    const validation = metadata.crops[crop].forecast;
    content = [
      ...forecastSummary(assessment, validation),
      historyChart(record.history, title, metadata, forecast),
      ...(validation && forecast.length ? forecastReliability(validation) : []),
      h(
        'p',
        {},
        h('strong', {}, messages.HISTORY_CARD.quality),
        messages.HISTORY_CARD.qualityDetail(record.quality),
      ),
      h('p', {class: 'note'}, messages.HISTORY_CARD.seriesBreak(changeYear)),
    ];
  }
  const heading = h('h3', {}, messages.HISTORY_CARD.title);
  return h('section', {class: 'card card-wide'}, heading, content);
}

/**
 * Shows the complete result of a site.
 * @param {Assessment} assessment Answer of the API.
 * @param {Site} site Site that was queried.
 * @param {Metadata} metadata Validation results and years.
 * @param {() => void} onCompare Adds the site to the comparison.
 * @return {Node[]} Content of the section.
 */
export function resultView(assessment, site, metadata, onCompare) {
  const {municipality, crop} = assessment;
  const isSeat = municipality.distance_km < SEAT_DISTANCE_KM;
  const seat = isSeat
    ? messages.RESULT.isSeat(municipality)
    : messages.RESULT.nearestSeat(municipality);
  const button = {type: 'button', onclick: onCompare};
  return [
    h(
      'div',
      {class: 'verdict'},
      h('h2', {}, messages.RESULT.title(crop, site.name)),
      verdict(assessment, metadata),
      h('p', {class: 'help'}, seat),
      h('button', button, messages.RESULT.addToComparison),
    ),
    h(
      'div',
      {class: 'cards'},
      historyCard(assessment, metadata),
      suitabilityCard(assessment),
      elevationCard(assessment, site.elevation),
      climateCard(assessment, metadata),
    ),
  ];
}

/**
 * @fileoverview Side-by-side summary of the stored sites.
 */

import {messages} from '../i18n/index.js';
import {siteId} from '../services/comparison_list.js';
import {periodLabels, PERIODS, yearlyRainfall} from '../services/summaries.js';
import {isKnown} from './charts.js';
import {comparisonChart, siteSample} from './comparison_chart.js';
import {h} from './dom.js';

/** @import {Assessment, Metadata, Period, StoredSite} from '../types.js' */

/**
 * Describes the zone of a site in one period.
 * @param {Assessment} assessment Answer of the API.
 * @param {Period} period Group of years.
 * @return {string} Class and mean yield, or why there is none.
 */
function zoneText(assessment, period) {
  if (assessment.status !== 'classified') {
    const {tooFar, notSupported} = messages.COMPARISON;
    return assessment.status === 'too_far' ? tooFar : notSupported;
  }
  const zone = assessment.zone[period];
  return zone
    ? messages.COMPARISON.zone(zone)
    : messages.COMPARISON.notEnoughData;
}

/**
 * Lists the facts of a site.
 * @param {Assessment} assessment Answer of the API.
 * @param {Metadata} metadata Years covered by the data.
 * @return {string[][]} Pairs of label and value.
 */
function facts(assessment, metadata) {
  const {crop_record: record, monthly_rainfall_mm: monthly} = assessment;
  const {warming} = assessment;
  const labels = periodLabels(metadata);
  const shares = record?.suitability_pct;
  const {missing} = messages.COMPARISON;
  const tests = metadata.crops[assessment.crop].forecast?.years ?? [];
  return [
    ...PERIODS.map((p) => [labels[p], zoneText(assessment, p)]),
    ...assessment.forecast.map((values, i) => [
      messages.COMPARISON.forecast(values.year),
      messages.COMPARISON.forecastValue(values, tests[i]),
    ]),
    [
      messages.COMPARISON.suitability,
      shares
        ? `${messages.formatNumber(shares.high + shares.medium)}%`
        : missing,
    ],
    [
      messages.COMPARISON.rainfall,
      monthly
        ? messages.COMPARISON.rainfallValue(yearlyRainfall(monthly))
        : missing,
    ],
    [
      messages.COMPARISON.temperature,
      warming ? messages.COMPARISON.temperatureValue(warming) : missing,
    ],
    [
      messages.COMPARISON.quality,
      record ? messages.QUALITY[record.quality] : missing,
    ],
  ];
}

/**
 * Shows the compared sites.
 * @param {Array<{site: StoredSite, assessment: Assessment}>} entries Sites
 *     with their answers.
 * @param {Metadata} metadata Years covered by the data.
 * @param {(id: string) => void} onRemove Receives the identifier of the site.
 * @return {Node} The list, or how to fill it.
 */
export function comparisonView(entries, metadata, onRemove) {
  if (!entries.length) return h('p', {}, messages.COMPARISON.empty);
  const items = entries.map(({site, assessment}) => {
    const rows = facts(assessment, metadata).map(([label, value]) =>
      h('div', {}, h('dt', {}, label), h('dd', {}, value)),
    );
    const button = {
      'type': 'button',
      'onclick': () => onRemove(siteId(site)),
      'aria-label': messages.COMPARISON.removeLabel(site.name),
    };
    return h(
      'li',
      {class: 'card'},
      h(
        'h3',
        {class: 'site-title'},
        siteSample(site.slot),
        messages.RESULT.title(site.crop, site.name),
      ),
      h('dl', {}, rows),
      h('button', button, messages.COMPARISON.remove),
    );
  });
  const list = h('ul', {class: 'sites'}, items);
  const series = entries.flatMap(({site, assessment}) => {
    const known = assessment.crop_record?.history.filter(isKnown) ?? [];
    const name = messages.RESULT.title(site.crop, site.name);
    const {forecast} = assessment;
    return known.length ? [{name, slot: site.slot, known, forecast}] : [];
  });
  if (!series.length) return list;
  return h(
    'div',
    {},
    h(
      'div',
      {class: 'card comparison-chart'},
      comparisonChart(series, metadata),
      h('p', {class: 'note'}, messages.COMPARISON.chartNote),
    ),
    list,
  );
}

/**
 * @fileoverview Side-by-side summary of the stored sites.
 */

import {messages} from '../i18n/index.js';
import {siteId} from '../services/comparison_list.js';
import {periodLabels, PERIODS, yearlyRainfall} from '../services/summaries.js';
import {h} from './dom.js';

/** @import {Assessment, ComparedSite, Metadata, Period} from '../types.js' */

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
  return [
    ...PERIODS.map((p) => [labels[p], zoneText(assessment, p)]),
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
 * @param {Array<{site: ComparedSite, assessment: Assessment}>} entries Sites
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
      h('h3', {}, messages.RESULT.title(site.crop, site.name)),
      h('dl', {}, rows),
      h('button', button, messages.COMPARISON.remove),
    );
  });
  return h('ul', {class: 'sites'}, items);
}

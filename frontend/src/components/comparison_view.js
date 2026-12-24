/**
 * @fileoverview Side-by-side summary of the stored sites.
 */

import {COMPARISON, formatNumber, QUALITY, RESULT} from '../i18n/es.js';
import {siteId} from '../services/comparison_list.js';
import {periodLabels, PERIODS, yearlyRainfall} from '../services/summaries.js';
import {h} from './dom.js';

/** Zone of a site in one period. */
function zoneText({status, zone}, period) {
  if (status === 'too_far') return COMPARISON.tooFar;
  if (status === 'not_supported') return COMPARISON.notSupported;
  return zone[period] ? COMPARISON.zone(zone[period]) : COMPARISON.notEnoughData;
}

/** Pairs of label and value for one site. */
function facts(assessment, metadata) {
  const {crop_record: record, monthly_rainfall_mm: monthly, warming} = assessment;
  const labels = periodLabels(metadata);
  const shares = record?.suitability_pct;
  return [
    ...PERIODS.map((p) => [labels[p], zoneText(assessment, p)]),
    [COMPARISON.suitability,
      shares ? `${formatNumber(shares.high + shares.medium)} %` : COMPARISON.missing],
    [COMPARISON.rainfall,
      monthly ? COMPARISON.rainfallValue(yearlyRainfall(monthly)) : COMPARISON.missing],
    [COMPARISON.temperature,
      warming ? COMPARISON.temperatureValue(warming) : COMPARISON.missing],
    [COMPARISON.quality, record ? QUALITY[record.quality] : COMPARISON.missing],
  ];
}

/**
 * @param {!Array<{site: !Object, assessment: !Object}>} entries
 * @param {!Object} metadata
 * @param {function(string)} onRemove Receives the identifier of the site.
 * @return {!Node}
 */
export function comparisonView(entries, metadata, onRemove) {
  if (!entries.length) return h('p', {}, COMPARISON.empty);
  return h('ul', {class: 'sites'}, entries.map(({site, assessment}) => h('li', {class: 'card'},
      h('h3', {}, RESULT.title(site.crop, site.name)),
      h('dl', {}, facts(assessment, metadata).map(([label, value]) =>
        h('div', {}, h('dt', {}, label), h('dd', {}, value)))),
      h('button', {type: 'button', onclick: () => onRemove(siteId(site)),
        'aria-label': COMPARISON.removeLabel(site.name)}, COMPARISON.remove))));
}

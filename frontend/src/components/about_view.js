/**
 * @fileoverview Sections that do not depend on the query: reliability and sources.
 */

import {CROP, RELIABILITY, SOURCES, titleCase} from '../i18n/es.js';
import {periodLabels} from '../services/summaries.js';
import {h} from './dom.js';

/**
 * Validation results in words.
 * @param {!Object} metadata
 * @return {!Array<!Node>}
 */
export function reliabilityView(metadata) {
  const labels = periodLabels(metadata);
  const cards = Object.entries(metadata.crops).map(([crop, validation]) => {
    const accuracy = validation.held_out_municipality;
    return h('section', {class: 'card'}, h('h3', {}, titleCase(CROP[crop])),
        h('p', {}, h('strong', {},
            validation.zone_supported ? RELIABILITY.shown : RELIABILITY.notShown),
        RELIABILITY.ranking(accuracy, labels)),
        h('p', {}, RELIABILITY.terciles(accuracy)),
        h('p', {}, RELIABILITY.climate(validation.climate_contribution)));
  });
  return [h('div', {class: 'cards'}, cards), h('p', {}, RELIABILITY.dataProblems)];
}

/**
 * List of sources with dates.
 * @param {!Array<{id: string, url: string, downloaded_on: string}>} sources
 * @return {!Array<!Node>}
 */
export function sourcesView(sources) {
  return sources.map(({id, url, downloaded_on: date}) => h('li', {},
      h('a', {href: url, target: '_blank', rel: 'noopener'}, SOURCES.name(id)),
      SOURCES.downloadedOn(date)));
}

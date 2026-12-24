/**
 * @fileoverview Sections that do not depend on the query: reliability and
 * sources.
 */

import {CROP, RELIABILITY, SOURCES, titleCase} from '../i18n/en.js';
import {CROPS, periodLabels} from '../services/summaries.js';
import {h} from './dom.js';

/** @import {Metadata, Source} from '../types.js' */

/**
 * Shows the validation results in words.
 * @param {Metadata} metadata Validation results.
 * @return {Node[]} Content of the section.
 */
export function reliabilityView(metadata) {
  const labels = periodLabels(metadata);
  const cards = CROPS.map((crop) => {
    const validation = metadata.crops[crop];
    const accuracy = validation.held_out_municipality;
    const shown = validation.zone_supported
      ? RELIABILITY.shown
      : RELIABILITY.notShown;
    return h(
      'section',
      {class: 'card'},
      h('h3', {}, titleCase(CROP[crop])),
      h('p', {}, h('strong', {}, shown), RELIABILITY.ranking(accuracy, labels)),
      h('p', {}, RELIABILITY.terciles(accuracy)),
      h('p', {}, RELIABILITY.climate(validation.climate_contribution)),
    );
  });
  return [
    h('div', {class: 'cards'}, cards),
    h('p', {}, RELIABILITY.dataProblems),
  ];
}

/**
 * Lists the sources with their dates.
 * @param {Source[]} sources External sources.
 * @return {Node[]} Items of the list.
 */
export function sourcesView(sources) {
  return sources.map(({id, url, downloaded_on: date}) => {
    const link = {href: url, target: '_blank', rel: 'noopener'};
    return h(
      'li',
      {},
      h('a', link, SOURCES.name(id)),
      SOURCES.downloadedOn(date),
    );
  });
}

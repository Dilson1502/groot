/**
 * @fileoverview Sections that do not depend on the query: reliability and
 * sources.
 */

import {titleCase} from '../i18n/format.js';
import {messages} from '../i18n/index.js';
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
      ? messages.RELIABILITY.shown
      : messages.RELIABILITY.notShown;
    return h(
      'section',
      {class: 'card'},
      h('h3', {}, titleCase(messages.CROP[crop])),
      h(
        'p',
        {},
        h('strong', {}, shown),
        messages.RELIABILITY.ranking(accuracy, labels),
      ),
      h('p', {}, messages.RELIABILITY.terciles(accuracy)),
      h('p', {}, messages.RELIABILITY.climate(validation.climate_contribution)),
      validation.forecast
        ? h('p', {}, messages.FORECAST.coverage(validation.forecast))
        : null,
    );
  });
  return [
    h('div', {class: 'cards'}, cards),
    h('p', {}, messages.RELIABILITY.dataProblems),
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
      h('a', link, messages.SOURCES.name(id)),
      messages.SOURCES.downloadedOn(date),
    );
  });
}

/**
 * @fileoverview How to read the page, how the method did and the sources.
 */

import {titleCase} from '../i18n/format.js';
import {messages} from '../i18n/index.js';
import {CROPS, periodLabels} from '../services/summaries.js';
import {h, s} from './dom.js';
import {levelBars, tenDots} from './marks.js';

/** @import {Crop, Metadata, Source} from '../types.js' */

/**
 * Explains one part of the result with its drawing.
 * @param {Element} drawing Drawing.
 * @param {{title: string, text: string}} words Title and text.
 * @return {HTMLElement} The card.
 */
function lesson(drawing, {title, text}) {
  return h(
    'section',
    {class: 'card lesson'},
    h('div', {class: 'lesson-drawing'}, drawing),
    h('h3', {}, title),
    h('p', {class: 'soft'}, text),
  );
}

/**
 * Draws a history that opens into a range.
 * @return {SVGElement} The drawing.
 */
function rangeDrawing() {
  const past = 'M2 44L22 36L42 46L62 30L82 34';
  const ends = 'M150 4V60M145 4h10M145 60h10';
  return s(
    'svg',
    {'viewBox': '0 0 180 64', 'aria-hidden': true},
    s('path', {class: 'fan-inner', d: 'M82 34L150 4V60Z'}),
    s('path', {class: 'series', d: past}),
    s('path', {class: 'fan-range', d: ends}),
  );
}

/**
 * Tells how the method did with a crop.
 * @param {Crop} crop Crop.
 * @param {Metadata} metadata Validation results.
 * @return {HTMLElement} The section.
 */
function cropMethod(crop, metadata) {
  const {METHOD} = messages;
  const validation = metadata.crops[crop];
  const accuracy = validation.held_out_municipality;
  const shown = validation.zone_supported ? METHOD.shown : METHOD.notShown;
  const texts = [
    `${shown} ${METHOD.ranking(accuracy, periodLabels(metadata))}`,
    METHOD.terciles(accuracy),
    METHOD.climate(validation.climate_contribution),
    ...(validation.forecast ? [METHOD.coverage(validation.forecast)] : []),
  ];
  return h(
    'section',
    {},
    h('h3', {}, titleCase(messages.CROP[crop])),
    texts.map((text) => h('p', {}, text)),
  );
}

/**
 * Lists the sources with their dates.
 * @param {Source[]} sources External sources.
 * @return {HTMLElement} The list.
 */
function sourceList(sources) {
  const items = sources.map(({id, url, downloaded_on: date}) => {
    const link = {href: url, target: '_blank', rel: 'noopener'};
    return h(
      'li',
      {},
      h('a', link, messages.SOURCES.name(id)),
      messages.SOURCES.downloadedOn(date),
    );
  });
  return h('ul', {}, items);
}

/**
 * Explains how to read the page.
 * @param {Metadata} metadata Validation results and sources.
 * @return {Node[]} Content of the section.
 */
export function guideView(metadata) {
  const {GUIDE, METHOD, SOURCES} = messages;
  return [
    h(
      'div',
      {class: 'lessons'},
      lesson(levelBars('high'), GUIDE.level),
      lesson(rangeDrawing(), GUIDE.range),
      lesson(tenDots(8), GUIDE.accuracy),
    ),
    h(
      'details',
      {class: 'card'},
      h('summary', {}, METHOD.title),
      h('p', {}, METHOD.forecast),
      CROPS.map((crop) => cropMethod(crop, metadata)),
      h('p', {}, METHOD.dataProblems),
    ),
    h(
      'details',
      {class: 'card'},
      h('summary', {}, SOURCES.title),
      sourceList(metadata.sources),
    ),
    h('p', {class: 'soft'}, GUIDE.advice),
  ];
}

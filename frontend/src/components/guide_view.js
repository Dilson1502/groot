/**
 * @fileoverview Explain how to read the page, how the method did and the
 * sources.
 */

import {convertToTitleCase} from '../i18n/format.js';
import {messages} from '../i18n/index.js';
import {CROPS, formatPeriods} from '../services/summaries.js';
import {h, s} from './dom.js';
import {drawLevelBars, drawTenDots} from './marks.js';

/** @import {Crop, Metadata, Source} from '../types.js' */

/** Fill this many dots in the drawing that explains the accuracy. */
const EXAMPLE_TIMES = 8;

/**
 * Explain one part of the result with its drawing.
 * @param {Element} drawing Drawing.
 * @param {{title: string, text: string}} words Title and text.
 * @return {HTMLElement} The card.
 */
function createLesson(drawing, {title, text}) {
  return h(
    'section',
    {class: 'card lesson'},
    h('div', {class: 'lesson-drawing'}, drawing),
    h('h3', {}, title),
    h('p', {class: 'soft'}, text),
  );
}

/**
 * Draw a history that opens into a range.
 * @return {SVGElement} The drawing.
 */
function drawRange() {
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
 * Tell how the method did with a crop.
 * @param {Crop} crop Crop.
 * @param {Metadata} metadata Validation results.
 * @return {HTMLElement} The section.
 */
function explainCropMethod(crop, metadata) {
  const {METHOD} = messages;
  const validation = metadata.crops[crop];
  const accuracy = validation.held_out_municipality;
  const shown = validation.zone_supported ? METHOD.shown : METHOD.notShown;
  const texts = [
    `${shown} ${METHOD.ranking(accuracy, formatPeriods(metadata))}`,
    METHOD.terciles(accuracy),
    METHOD.climate(validation.climate_contribution),
    ...(validation.forecast ? [METHOD.coverage(validation.forecast)] : []),
  ];
  return h(
    'section',
    {},
    h('h3', {}, convertToTitleCase(messages.CROP[crop])),
    texts.map((text) => h('p', {}, text)),
  );
}

/**
 * List the sources with their dates.
 * @param {Source[]} sources External sources.
 * @return {HTMLElement} The list.
 */
function listSources(sources) {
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
 * Explain how to read the page.
 * @param {Metadata} metadata Validation results and sources.
 * @return {Node[]} Content of the section.
 */
export function createGuideView(metadata) {
  const {GUIDE, METHOD, SOURCES} = messages;
  return [
    h(
      'div',
      {class: 'lessons'},
      createLesson(drawLevelBars('high'), GUIDE.level),
      createLesson(drawRange(), GUIDE.range),
      createLesson(drawTenDots(EXAMPLE_TIMES), GUIDE.accuracy),
    ),
    h(
      'details',
      {class: 'card'},
      h('summary', {}, METHOD.title),
      h('p', {}, METHOD.forecast),
      CROPS.map((crop) => explainCropMethod(crop, metadata)),
      h('p', {}, METHOD.dataProblems),
    ),
    h(
      'details',
      {class: 'card'},
      h('summary', {}, SOURCES.title),
      listSources(metadata.sources),
    ),
    h('p', {class: 'soft'}, GUIDE.advice),
  ];
}

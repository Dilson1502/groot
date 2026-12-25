/**
 * @fileoverview Connects the API, the form, the map and the views.
 */

import {
  ApiError,
  fetchAssessment,
  fetchMetadata,
  fetchMunicipalities,
} from './clients/backend.js';
import {reliabilityView, sourcesView} from './components/about_view.js';
import {comparisonView} from './components/comparison_view.js';
import {h} from './components/dom.js';
import {CountryMap} from './components/map.js';
import {resultView} from './components/result_view.js';
import {placeName} from './i18n/format.js';
import {messages, setLanguage} from './i18n/index.js';
import {AddResult, ComparisonList, LIMIT} from './services/comparison_list.js';
import {
  MAX_ELEVATION_M,
  parseCoordinates,
  parseElevation,
} from './services/coordinates.js';
import {
  addressIn,
  isLanguage,
  readLanguage,
  storeLanguage,
} from './services/language_preference.js';
import {MunicipalityIndex} from './services/municipality_index.js';
import {CROPS} from './services/summaries.js';

/**
 * @import {
 *   Assessment, ComparedSite, Crop, Language, Metadata, Municipality, Point,
 *   Site,
 * } from './types.js'
 */

/**
 * Writes a message in the current language. What is on screen is kept like
 * this, to write it again when the language changes.
 * @typedef {() => string} Message
 */

/**
 * Finds an element of the page.
 * @param {string} id Identifier.
 * @return {HTMLElement} The element.
 */
function byId(id) {
  const node = document.getElementById(id);
  if (!node) throw new Error(`Missing element: ${id}`);
  return node;
}

/**
 * Finds a text field of the page.
 * @param {string} id Identifier.
 * @return {HTMLInputElement} The field.
 */
function inputById(id) {
  return /** @type {HTMLInputElement} */ (byId(id));
}

/**
 * Explains a failure to the person.
 * @param {unknown} failure What was thrown.
 * @return {Message} The message.
 */
function describeFailure(failure) {
  if (!(failure instanceof ApiError)) throw failure;
  const {code, suggestion} = failure;
  return () => messages.apiErrorMessage(code, suggestion);
}

/** Coordinates the page. */
class Application {
  /**
   * Creates the parts of the page.
   * @param {Municipality[]} municipalities Every municipality.
   * @param {Metadata} metadata Validation results, sources and outline.
   * @param {Storage|null} storage Browser storage, if it is available.
   */
  constructor(municipalities, metadata, storage) {
    this.municipalities_ = municipalities;
    this.metadata_ = metadata;
    this.index_ = new MunicipalityIndex(municipalities);
    this.siteInput_ = inputById('site');
    this.elevationInput_ = inputById('elevation');
    /** @type {Site|null} */
    this.site_ = null;
    /** @type {Assessment|null} */
    this.assessment_ = null;
    /** @type {Message|null} */
    this.error_ = null;
    this.lastQuery_ = 0;
    this.comparison_ = new ComparisonList(storage);
    this.map_ = new CountryMap(byId('map'), metadata.outline, (point) => {
      this.selectPoint_(point);
    });
  }

  /**
   * Connects the events and draws the initial state.
   * @return {Promise<void>} Resolves when the comparison is drawn.
   */
  start() {
    const names = this.municipalities_.map((m) =>
      h('option', {value: placeName(m)}),
    );
    byId('municipality-list').append(...names);
    byId('query-form').addEventListener('submit', (event) => {
      event.preventDefault();
      this.query_({moveFocus: true});
    });
    for (const crop of CROPS) {
      inputById(`crop-${crop}`).addEventListener('change', () => {
        this.drawMunicipalities_();
        if (this.site_) this.query_();
      });
    }
    return this.draw();
  }

  /**
   * Draws everything in the current language, without repeating the query.
   * @return {Promise<void>} Resolves when the comparison is drawn.
   */
  draw() {
    const {sources} = this.metadata_;
    byId('reliability').replaceChildren(...reliabilityView(this.metadata_));
    byId('sources').replaceChildren(...sourcesView(sources));
    byId('notice').textContent = this.error_?.() ?? '';
    byId('comparison-notice').textContent = '';
    this.drawMunicipalities_();
    this.drawResult_();
    return this.drawComparison_();
  }

  /**
   * Reads the chosen crop.
   * @return {Crop} The crop.
   * @private
   */
  get crop_() {
    return inputById('crop-cocoa').checked ? 'cocoa' : 'coffee';
  }

  /**
   * Queries a point of the map.
   * @param {Point} point Touched point.
   * @return {void}
   * @private
   */
  selectPoint_({lat, lon}) {
    this.siteInput_.value = `${lat}, ${lon}`;
    this.query_();
  }

  /**
   * Queries the site of the form and shows the result.
   * @param {{moveFocus?: boolean}} options Whether to go to the result.
   * @return {Promise<void>} Resolves when the result is drawn.
   * @private
   */
  async query_({moveFocus = false} = {}) {
    const query = ++this.lastQuery_;
    const crop = this.crop_;
    const site = this.readSite_();
    if (typeof site === 'function') {
      this.showError_(site);
      return;
    }
    let assessment;
    /** @type {Message} */
    let error = () => '';
    try {
      assessment = await fetchAssessment({...site, crop});
    } catch (failure) {
      error = describeFailure(failure);
    }
    // A later query may have finished first: its result is the one that counts.
    if (query !== this.lastQuery_) return;
    if (!assessment) {
      this.showError_(error);
      return;
    }
    byId('notice').textContent = '';
    this.siteInput_.setAttribute('aria-invalid', 'false');
    this.error_ = null;
    this.site_ = site;
    this.assessment_ = assessment;
    this.map_.mark(site);
    this.drawResult_();
    if (moveFocus) {
      const result = byId('result');
      result.focus({preventScroll: true});
      result.scrollIntoView({block: 'start'});
    }
  }

  /**
   * Draws the last assessment, or nothing when there is none.
   * @return {void}
   * @private
   */
  drawResult_() {
    const site = this.site_;
    const assessment = this.assessment_;
    if (!site || !assessment) {
      byId('result').replaceChildren();
      return;
    }
    const view = resultView(assessment, site, this.metadata_, () => {
      this.compare_({...site, crop: assessment.crop});
    });
    byId('result').replaceChildren(...view);
  }

  /**
   * Explains why there is no result.
   * @param {Message} message Explanation.
   * @return {void}
   * @private
   */
  showError_(message) {
    byId('notice').textContent = message();
    this.siteInput_.setAttribute('aria-invalid', 'true');
    this.error_ = message;
    this.site_ = null;
    this.assessment_ = null;
    this.drawResult_();
  }

  /**
   * Reads the form.
   * @return {Site|Message} The site, or what is wrong with the form.
   * @private
   */
  readSite_() {
    const elevationText = this.elevationInput_.value.trim();
    const elevation = elevationText ? parseElevation(elevationText) : null;
    if (Number.isNaN(elevation)) {
      return () => messages.FORM.invalidElevation(MAX_ELEVATION_M);
    }
    const text = this.siteInput_.value.trim();
    if (!text) return () => messages.FORM.emptySite;
    const point = parseCoordinates(text);
    if (point) return {...point, elevation, name: `${point.lat}, ${point.lon}`};
    const matches = this.index_.find(text);
    if (matches.length > 1) return () => messages.FORM.ambiguousSite(matches);
    if (!matches.length) return () => messages.FORM.unknownSite;
    const [{lat, lon}] = matches;
    return {lat, lon, elevation, name: placeName(matches[0])};
  }

  /**
   * Adds a site to the comparison and shows it.
   * @param {ComparedSite} site Site to add.
   * @return {Promise<void>} Resolves when the comparison is drawn.
   * @private
   */
  async compare_(site) {
    const outcome = this.comparison_.add(site);
    const {COMPARISON} = messages;
    let message = COMPARISON.added(this.comparison_.sites.length, LIMIT);
    if (outcome === AddResult.DUPLICATE) message = COMPARISON.duplicate;
    if (outcome === AddResult.FULL) message = COMPARISON.full(LIMIT);
    byId('comparison-notice').textContent = message;
    await this.drawComparison_();
    byId('comparison-title').scrollIntoView({block: 'start'});
  }

  /**
   * Draws the comparison.
   * @return {Promise<void>} Resolves when it is drawn.
   * @private
   */
  async drawComparison_() {
    let entries;
    try {
      entries = await Promise.all(
        this.comparison_.sites.map(async (site) => {
          const assessment = await fetchAssessment(site);
          return {site, assessment};
        }),
      );
    } catch (failure) {
      byId('comparison-notice').textContent = describeFailure(failure)();
      return;
    }
    const view = comparisonView(entries, this.metadata_, (id) => {
      this.comparison_.remove(id);
      byId('comparison-notice').textContent = messages.COMPARISON.removed;
      this.drawComparison_();
    });
    byId('comparison').replaceChildren(view);
  }

  /**
   * Draws the municipalities with the chosen crop.
   * @return {void}
   * @private
   */
  drawMunicipalities_() {
    const crop = this.crop_;
    const withCrop = this.municipalities_.filter((m) => m.crops.includes(crop));
    this.map_.showMunicipalities(withCrop);
    byId('map-caption').textContent = messages.MAP.caption(
      withCrop.length,
      crop,
    );
  }
}

/**
 * Finds the local storage.
 * @return {Storage|null} Null when the browser blocks it.
 */
function browserStorage() {
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

/**
 * Writes the fixed texts of the page in a language.
 * @param {Language} language Language.
 * @return {void}
 */
function showLanguage(language) {
  setLanguage(language);
  document.documentElement.lang = language;
  for (const node of document.querySelectorAll('[data-text]')) {
    const key = node.getAttribute('data-text') ?? '';
    node.textContent = messages.STATIC_TEXT[key];
  }
  for (const button of document.querySelectorAll('[data-language]')) {
    const pressed = button.getAttribute('data-language') === language;
    button.setAttribute('aria-pressed', String(pressed));
  }
}

/**
 * Loads the data and starts the page.
 * @return {Promise<void>} Resolves when the page is ready.
 */
async function main() {
  const storage = browserStorage();
  /**
   * Draws what depends on the data, once there is any.
   * @type {() => void}
   */
  let draw = () => {};
  showLanguage(readLanguage(window.location.href, storage));
  for (const button of document.querySelectorAll('[data-language]')) {
    button.addEventListener('click', () => {
      const language = button.getAttribute('data-language');
      if (!isLanguage(language)) return;
      storeLanguage(language, storage);
      const address = addressIn(window.location.href, language);
      window.history.replaceState(null, '', address);
      showLanguage(language);
      draw();
    });
  }
  try {
    const [municipalities, metadata] = await Promise.all([
      fetchMunicipalities(),
      fetchMetadata(),
    ]);
    const application = new Application(municipalities, metadata, storage);
    draw = () => {
      application.draw();
    };
    await application.start();
  } catch (failure) {
    const message = describeFailure(failure);
    draw = () => {
      byId('notice').textContent = message();
    };
    draw();
  }
}

await main();

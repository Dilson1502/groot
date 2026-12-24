/**
 * @fileoverview Connects the API, the form, the map and the views.
 */

import {fetchAssessment, fetchMetadata, fetchMunicipalities} from './clients/backend.js';
import {reliabilityView, sourcesView} from './components/about_view.js';
import {comparisonView} from './components/comparison_view.js';
import {h} from './components/dom.js';
import {CountryMap} from './components/map.js';
import {resultView} from './components/result_view.js';
import {
  apiErrorMessage, COMPARISON, FORM, MAP, placeName, STATIC_TEXT,
} from './i18n/es.js';
import {AddResult, ComparisonList, LIMIT} from './services/comparison_list.js';
import {MAX_ELEVATION_M, parseCoordinates, parseElevation} from './services/coordinates.js';
import {MunicipalityIndex} from './services/municipality_index.js';

const byId = (id) => document.getElementById(id);

/** Coordinates the page. */
class Application {
  constructor(municipalities, metadata) {
    this.municipalities_ = municipalities;
    this.metadata_ = metadata;
    this.index_ = new MunicipalityIndex(municipalities);
    this.form_ = byId('query-form');
    this.site_ = null;
    this.lastQuery_ = 0;
    this.comparison_ = new ComparisonList(browserStorage());
    this.map_ = new CountryMap(
        byId('map'), metadata.outline, (point) => this.selectPoint_(point));
  }

  /** Connects the events and draws the initial state. */
  start() {
    byId('municipality-list').append(
        ...this.municipalities_.map((m) => h('option', {value: placeName(m)})));
    byId('reliability').append(...reliabilityView(this.metadata_));
    byId('sources').append(...sourcesView(this.metadata_.sources));
    this.form_.addEventListener('submit', (event) => {
      event.preventDefault();
      this.query_({moveFocus: true});
    });
    for (const radio of this.form_.crop) {
      radio.addEventListener('change', () => {
        this.drawMunicipalities_();
        if (this.site_) this.query_();
      });
    }
    this.drawMunicipalities_();
    return this.drawComparison_();
  }

  get crop_() {
    return this.form_.crop.value;
  }

  /** @private */
  selectPoint_({lat, lon}) {
    this.form_.site.value = `${lat}, ${lon}`;
    this.query_();
  }

  /** @private */
  async query_({moveFocus = false} = {}) {
    const query = ++this.lastQuery_;
    const crop = this.crop_;
    let assessment = null;
    let {site, error} = this.readSite_();
    if (!error) {
      try {
        assessment = await fetchAssessment({...site, crop});
      } catch (failure) {
        error = apiErrorMessage(failure.code, failure.suggestion);
      }
    }
    // A later query may have finished first: its result is the one that counts.
    if (query !== this.lastQuery_) return;
    byId('notice').textContent = error ?? '';
    this.form_.site.setAttribute('aria-invalid', String(Boolean(error)));
    this.site_ = error ? null : site;
    const result = byId('result');
    if (error) {
      result.replaceChildren();
      return;
    }
    this.map_.mark(site);
    result.replaceChildren(...resultView(
        assessment, site, this.metadata_, () => this.compare_({...site, crop})));
    if (moveFocus) {
      result.focus({preventScroll: true});
      result.scrollIntoView({block: 'start'});
    }
  }

  /**
   * Reads the form.
   * @return {{site: (!Object|undefined), error: (string|undefined)}}
   * @private
   */
  readSite_() {
    const elevationText = this.form_.elevation.value.trim();
    const elevation = elevationText ? parseElevation(elevationText) : null;
    if (Number.isNaN(elevation)) return {error: FORM.invalidElevation(MAX_ELEVATION_M)};
    const text = this.form_.site.value.trim();
    if (!text) return {error: FORM.emptySite};
    const point = parseCoordinates(text);
    if (point) return {site: {...point, elevation, name: `${point.lat}, ${point.lon}`}};
    const matches = this.index_.find(text);
    if (matches.length > 1) return {error: FORM.ambiguousSite(matches)};
    if (!matches.length) return {error: FORM.unknownSite};
    const [{lat, lon}] = matches;
    return {site: {lat, lon, elevation, name: placeName(matches[0])}};
  }

  /** @private */
  async compare_(site) {
    const messages = {
      [AddResult.ADDED]: () => COMPARISON.added(this.comparison_.sites.length, LIMIT),
      [AddResult.DUPLICATE]: () => COMPARISON.duplicate,
      [AddResult.FULL]: () => COMPARISON.full(LIMIT),
    };
    byId('comparison-notice').textContent = messages[this.comparison_.add(site)]();
    await this.drawComparison_();
    byId('comparison-title').scrollIntoView({block: 'start'});
  }

  /** @private */
  async drawComparison_() {
    let entries;
    try {
      entries = await Promise.all(this.comparison_.sites.map(
          async (site) => ({site, assessment: await fetchAssessment(site)})));
    } catch (failure) {
      byId('comparison-notice').textContent =
          apiErrorMessage(failure.code, failure.suggestion);
      return;
    }
    byId('comparison').replaceChildren(comparisonView(entries, this.metadata_, (id) => {
      this.comparison_.remove(id);
      byId('comparison-notice').textContent = COMPARISON.removed;
      this.drawComparison_();
    }));
  }

  /** @private */
  drawMunicipalities_() {
    const crop = this.crop_;
    const withCrop = this.municipalities_.filter((m) => m.crops.includes(crop));
    this.map_.showMunicipalities(withCrop);
    byId('map-caption').textContent = MAP.caption(withCrop.length, crop);
  }
}

/** Local storage, or null when the browser blocks it. */
function browserStorage() {
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

for (const node of document.querySelectorAll('[data-text]')) {
  node.textContent = STATIC_TEXT[node.dataset.text];
}
try {
  const [municipalities, metadata] =
      await Promise.all([fetchMunicipalities(), fetchMetadata()]);
  await new Application(municipalities, metadata).start();
} catch (error) {
  byId('notice').textContent = apiErrorMessage(error.code, error.suggestion);
  throw error;
}

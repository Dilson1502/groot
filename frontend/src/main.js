/**
 * @fileoverview Connects the API, the choices of the person and the views.
 */

import {
  ApiError,
  fetchAssessment,
  fetchMetadata,
  fetchMunicipalities,
} from './clients/backend.js';
import {comparisonView} from './components/comparison_view.js';
import {byId, h, inputById} from './components/dom.js';
import {guideView} from './components/guide_view.js';
import {locatorMap} from './components/map.js';
import {icon} from './components/marks.js';
import {picker} from './components/picker.js';
import {plotForm} from './components/plot_form.js';
import {missingView, resultView} from './components/result_view.js';
import {Sheet} from './components/sheet.js';
import {titleCase} from './i18n/format.js';
import {messages, setLanguage} from './i18n/index.js';
import {AddResult, ComparisonList, LIMIT} from './services/comparison_list.js';
import {
  addressIn,
  isLanguage,
  readLanguage,
  storeLanguage,
} from './services/language_preference.js';
import {Selection} from './services/selection.js';
import {CROPS} from './services/summaries.js';

/**
 * @import {
 *   Assessment, Crop, Language, Message, Metadata, Municipality, Point, Tab,
 * } from './types.js'
 */
/** @import {PointAnswer} from './components/plot_form.js' */

/** @type {Tab[]} */
const TABS = ['explore', 'compare', 'guide'];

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
    this.byCode_ = new Map(municipalities.map((m) => [m.code, m]));
    this.metadata_ = metadata;
    this.selection_ = new Selection();
    this.sheet_ = new Sheet();
    this.comparison_ = new ComparisonList(
      storage,
      (crop, code) => this.byCode_.get(code)?.crops.includes(crop) ?? false,
    );
    /** @type {Tab} */
    this.tab_ = 'explore';
    /** @type {Assessment|null} */
    this.assessment_ = null;
    /** @type {Message|null} */
    this.error_ = null;
    this.lastQuery_ = 0;
    this.lastComparison_ = 0;
    /**
     * Answers about the seats, which the comparison asks for many times.
     * @type {Map<string, Promise<Assessment>>}
     */
    this.seats_ = new Map();
  }

  /**
   * Connects the events and draws the initial state.
   * @return {Promise<void>} Resolves when the comparison is drawn.
   */
  start() {
    for (const crop of CROPS) {
      inputById(`crop-${crop}`).addEventListener('change', () =>
        this.changeCrop_(crop),
      );
    }
    for (const button of document.querySelectorAll('[data-open]')) {
      button.addEventListener('click', () => {
        const name = button.getAttribute('data-open');
        const tab = TABS.find((known) => known === name);
        if (tab) this.openTab_(tab);
      });
    }
    byId('search').addEventListener('click', () => this.pick_(null, true));
    byId('department').addEventListener('click', () => this.pick_(null));
    byId('municipality').addEventListener('click', () =>
      this.pick_(this.selection_.department),
    );
    byId('change').addEventListener('click', () => {
      this.showForm_(document.body.dataset.form !== 'open');
    });
    return this.draw();
  }

  /**
   * Draws everything in the current language, without repeating the query.
   * @return {Promise<void>} Resolves when the comparison is drawn.
   */
  draw() {
    byId('guide-content').replaceChildren(...guideView(this.metadata_));
    byId('notice').textContent = this.error_?.() ?? '';
    this.drawSelection_();
    this.drawTabs_();
    this.drawResult_();
    return this.drawComparison_();
  }

  /**
   * Opens a part of the page.
   * @param {Tab} tab Part to open.
   * @return {void}
   * @private
   */
  openTab_(tab) {
    this.tab_ = tab;
    this.showForm_(false);
    byId('comparison-notice').textContent = '';
    this.drawTabs_();
    window.scrollTo({top: 0});
  }

  /**
   * Shows or hides the form on small screens once there is a municipality.
   * @param {boolean} isOpen Whether to show it.
   * @return {void}
   * @private
   */
  showForm_(isOpen) {
    document.body.dataset.form = isOpen ? 'open' : 'closed';
    byId('change').setAttribute('aria-expanded', String(isOpen));
  }

  /**
   * Changes the crop of the whole page. The municipality stays.
   * @param {Crop} crop New crop.
   * @return {void}
   * @private
   */
  changeCrop_(crop) {
    this.selection_.crop = crop;
    this.showForm_(false);
    byId('comparison-notice').textContent = '';
    this.drawSelection_();
    this.drawComparison_();
    this.query_();
  }

  /**
   * Opens the list to choose the municipality of the result.
   * @param {string|null} department Department to open, or null for all.
   * @param {boolean} [focusSearch] Whether to start typing at once.
   * @return {void}
   * @private
   */
  pick_(department, focusSearch = false) {
    this.openPicker_({
      title: messages.PICKER.search,
      department,
      focusSearch,
      onPick: (municipality) => this.choose_(municipality),
    });
  }

  /**
   * Opens the list of the municipalities with the chosen crop.
   * @param {{title: string, department: string|null, focusSearch: boolean,
   *     onPick: (municipality: Municipality) => void}} options Title, what to
   *     show first and what to do with the chosen one.
   * @return {void}
   * @private
   */
  openPicker_({title, onPick, ...options}) {
    const {crop} = this.selection_;
    const municipalities = this.municipalities_.filter((m) =>
      m.crops.includes(crop),
    );
    const content = picker({
      ...options,
      municipalities,
      crop,
      onPick: (municipality) => {
        this.sheet_.close();
        onPick(municipality);
      },
    });
    this.sheet_.open({title, content});
  }

  /**
   * Shows the result of a municipality.
   * @param {Municipality} municipality Chosen municipality.
   * @return {Promise<void>} Resolves when the result is drawn.
   * @private
   */
  async choose_(municipality) {
    this.selection_.choose(municipality);
    this.drawSelection_();
    this.openTab_('explore');
    await this.query_();
    document.getElementById('result-title')?.focus({preventScroll: true});
  }

  /**
   * Asks for the chosen municipality and shows the result.
   * @return {Promise<void>} Resolves when the result is drawn.
   * @private
   */
  async query_() {
    const query = ++this.lastQuery_;
    const {crop, municipality, site, hasCrop} = this.selection_;
    /** @type {Assessment|null} */
    let assessment = null;
    /** @type {Message|null} */
    let error = null;
    if (municipality && site && hasCrop) {
      try {
        const place = {...site, crop, municipality: municipality.code};
        assessment = await fetchAssessment(place);
      } catch (failure) {
        error = describeFailure(failure);
      }
    }
    // A later query may have finished first: its result is the one that counts.
    if (query !== this.lastQuery_) return;
    this.assessment_ = assessment;
    this.error_ = error;
    byId('notice').textContent = error?.() ?? '';
    if (error) this.showForm_(true);
    this.drawResult_();
  }

  /**
   * Opens the form with the coordinates of the plot.
   * @return {void}
   * @private
   */
  editPlot_() {
    const {municipality, site} = this.selection_;
    if (!municipality || !site) return;
    const content = plotForm({
      site,
      municipality,
      onPoint: (point, elevation) =>
        this.checkPoint_(municipality, point, elevation),
      onReset: () => {
        this.selection_.useSeat();
        this.closePlot_();
      },
    });
    this.sheet_.open({title: messages.PLOT.title, content});
  }

  /**
   * Closes the form of the plot and shows the result again.
   * @return {Promise<void>} Resolves when the result is drawn.
   * @private
   */
  async closePlot_() {
    this.sheet_.close();
    this.drawSelection_();
    await this.query_();
    document.getElementById('result-title')?.focus({preventScroll: true});
  }

  /**
   * Uses the point of a plot. The municipality only changes if the person says
   * so, even when another one is nearer.
   * @param {Municipality} municipality Chosen municipality.
   * @param {Point} point Coordinates of the plot.
   * @param {number|null} elevation Elevation of the plot, if it is known.
   * @return {Promise<PointAnswer>} What is wrong, a question, or null when the
   *     point is in use.
   * @private
   */
  async checkPoint_(municipality, point, elevation) {
    const {crop} = this.selection_;
    let assessment;
    try {
      const place = {...point, crop, municipality: municipality.code};
      assessment = await fetchAssessment(place);
    } catch (failure) {
      return {error: describeFailure(failure)()};
    }
    /**
     * Uses the point in a municipality.
     * @param {Municipality} chosen Municipality.
     * @return {void}
     */
    const accept = (chosen) => {
      if (chosen !== municipality) this.selection_.choose(chosen);
      this.selection_.usePlot(point, elevation);
      this.closePlot_();
    };
    const nearer = this.byCode_.get(assessment.nearest_with_crop.code);
    if (nearer && nearer !== municipality) {
      return {
        nearer,
        onChange: () => accept(nearer),
        onStay: () => accept(municipality),
      };
    }
    accept(municipality);
    return null;
  }

  /**
   * Writes the crop and the municipality in use, and marks them on the map.
   * @return {void}
   * @private
   */
  drawSelection_() {
    const {crop, department, municipality, site} = this.selection_;
    const {choose} = messages.PICKER;
    const name = municipality ? titleCase(municipality.name) : choose;
    document.body.dataset.crop = crop;
    inputById(`crop-${crop}`).checked = true;
    if (municipality) document.body.dataset.chosen = municipality.code;
    byId('chosen').textContent = `${titleCase(messages.CROP[crop])} · ${name}`;
    byId('department-name').textContent = department
      ? titleCase(department)
      : choose;
    byId('municipality-name').textContent = name;
    const label = messages.MAP.label(municipality);
    byId('map').replaceChildren(
      locatorMap(this.metadata_.outline, site, label),
    );
  }

  /**
   * Marks the open part of the page.
   * @return {void}
   * @private
   */
  drawTabs_() {
    document.body.dataset.tab = this.tab_;
    for (const button of document.querySelectorAll('[data-open]')) {
      const isOpen = button.getAttribute('data-open') === this.tab_;
      if (isOpen) button.setAttribute('aria-current', 'page');
      else button.removeAttribute('aria-current');
    }
  }

  /**
   * Draws the last assessment, or how to get one.
   * @return {void}
   * @private
   */
  drawResult_() {
    const {crop, municipality, site, hasCrop} = this.selection_;
    const assessment = this.assessment_;
    /** @type {Node[]} */
    let view = [];
    if (municipality && !hasCrop) {
      const text = messages.PICKER.missing(crop, municipality);
      view = missingView(municipality, text, () => this.pick_(null, true));
    } else if (assessment && site) {
      const {code} = assessment.municipality;
      view = resultView(assessment, site, this.metadata_, {
        onDetails: (content) => this.sheet_.open(content),
        onPlot: () => this.editPlot_(),
        onCompare: () => this.compare_(code),
        isCompared: this.comparison_.has(crop, code),
      });
    } else if (!municipality) {
      const onclick = () => this.pick_(null, true);
      const button = {type: 'button', class: 'primary', onclick};
      const text = messages.PICKER.search;
      view = [
        h('div', {class: 'empty'}, h('button', button, icon('search'), text)),
      ];
    }
    byId('explore').replaceChildren(...view);
  }

  /**
   * Adds a municipality to the comparison of its crop and opens it.
   * @param {string} code Code of the municipality.
   * @return {Promise<void>} Resolves when the comparison is drawn.
   * @private
   */
  async compare_(code) {
    const outcome = this.comparison_.add(this.selection_.crop, code);
    this.openTab_('compare');
    if (outcome === AddResult.FULL) {
      byId('comparison-notice').textContent = messages.COMPARISON.full;
    }
    await this.drawComparison_();
    this.drawResult_();
    byId('compare-title').focus({preventScroll: true});
  }

  /**
   * Asks for a municipality with the coordinates of its seat.
   * @param {Crop} crop Crop.
   * @param {string} code Code of the municipality.
   * @return {Promise<Assessment>} The assessment.
   * @private
   */
  fetchSeat_(crop, code) {
    const key = `${crop}:${code}`;
    let answer = this.seats_.get(key);
    if (!answer) {
      const {lat, lon} = /** @type {Municipality} */ (this.byCode_.get(code));
      answer = fetchAssessment({lat, lon, crop, municipality: code});
      // A failure is not kept, so that the next time asks again.
      answer.catch(() => this.seats_.delete(key));
      this.seats_.set(key, answer);
    }
    return answer;
  }

  /**
   * Draws the comparison of the chosen crop.
   * @return {Promise<void>} Resolves when it is drawn.
   * @private
   */
  async drawComparison_() {
    const drawing = ++this.lastComparison_;
    const {crop} = this.selection_;
    const list = this.comparison_.of(crop);
    const {COMPARISON, CROP} = messages;
    byId('compare-title').textContent = COMPARISON.title(crop);
    byId('compared-count').textContent = list.length ? String(list.length) : '';
    const switches = CROPS.map((other) => {
      const count = this.comparison_.of(other).length;
      const text = `${titleCase(CROP[other])} (${count})`;
      const attributes = {
        'type': 'button',
        'aria-pressed': String(other === crop),
        'onclick': () => {
          this.changeCrop_(other);
          byId('compare-title').focus({preventScroll: true});
        },
      };
      return h('button', attributes, text);
    });
    byId('crop-switch').replaceChildren(...switches);
    let entries;
    try {
      entries = await Promise.all(
        list.map(async ({code, slot}) => {
          return {slot, assessment: await this.fetchSeat_(crop, code)};
        }),
      );
    } catch (failure) {
      byId('comparison-notice').textContent = describeFailure(failure)();
      return;
    }
    // The list may have changed while the answers arrived.
    if (drawing !== this.lastComparison_) return;
    const view = comparisonView(entries, crop, this.metadata_, {
      onAdd: list.length < LIMIT ? () => this.addToComparison_() : null,
      onDetails: (content) => this.sheet_.open(content),
      onOpen: (code) => {
        const municipality = this.byCode_.get(code);
        if (municipality) this.choose_(municipality);
      },
      onRemove: (code) => {
        this.comparison_.remove(crop, code);
        this.drawComparison_();
        this.drawResult_();
        byId('compare-title').focus({preventScroll: true});
      },
    });
    byId('comparison').replaceChildren(...view);
  }

  /**
   * Opens the list to add a municipality to the comparison.
   * @return {void}
   * @private
   */
  addToComparison_() {
    this.openPicker_({
      title: messages.COMPARISON.addCrop(this.selection_.crop),
      department: null,
      focusSearch: false,
      onPick: ({code}) => this.compare_(code),
    });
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

/**
 * @fileoverview Test the page logic: node --test frontend/tests/app.test.mjs
 */

/**
 * @import {
 *   ComparisonTest, Crop, Municipality, Point, YearRecord, YieldForecast,
 * } from '../src/types.js'
 */

import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';

import {ApiError, fetchAssessment} from '../src/clients/backend.js';
import {
  createScale,
  buildHistoryPath,
  isKnown,
  findNearestYear,
} from '../src/components/chart_scale.js';
import {createYearState} from '../src/components/year_chart.js';
import {explainApiError, STATIC_TEXT} from '../src/i18n/en.js';
import {convertToTitleCase} from '../src/i18n/format.js';
import {MESSAGES} from '../src/i18n/index.js';
import {
  AddResult,
  ComparisonList,
  LIMIT,
} from '../src/services/comparison_list.js';
import {parseCoordinates, parseElevation} from '../src/services/coordinates.js';
import {
  buildAddress,
  readLanguage,
  storeLanguage,
} from '../src/services/language_preference.js';
import {
  groupByDepartment,
  searchMunicipalities,
} from '../src/services/municipality_list.js';
import {Selection} from '../src/services/selection.js';
import {
  compareForecasts,
  countOwnYears,
  formatPeriods,
  convertToTimesInTen,
  sumYearlyRainfall,
} from '../src/services/summaries.js';

/**
 * Imitate the storage of the browser.
 * @param {Map<string, string>} data Stored values.
 * @return {Pick<Storage, 'getItem'|'setItem'>} The storage.
 */
function createFakeStorage(data) {
  return {
    getItem: (key) => data.get(key) ?? null,
    setItem: (key, value) => {
      data.set(key, value);
    },
  };
}

/**
 * Create a municipality.
 * @param {string} name Name, in capitals.
 * @param {Partial<Municipality>} [facts] What differs from the usual.
 * @return {Municipality} The municipality.
 */
function createMunicipality(name, facts = {}) {
  return {
    code: '41551',
    name,
    department: 'HUILA',
    lat: 1.85,
    lon: -76.05,
    elevation_m: 1300,
    crops: ['coffee'],
    zone_classes: {},
    ...facts,
  };
}

/**
 * Create a comparison that accepts every municipality.
 * @param {Map<string, string>} [data] Stored values.
 * @return {ComparisonList} The comparison.
 */
function createComparison(data = new Map()) {
  return new ComparisonList(createFakeStorage(data), () => true);
}

const METADATA = /** @type {import('../src/types.js').Metadata} */ ({
  first_year: 2007,
  last_year_old_series: 2018,
  last_year: 2025,
});

test('reads coordinates with a decimal point or comma', () => {
  assert.deepEqual(parseCoordinates('1.85, -76.05'), {lat: 1.85, lon: -76.05});
  assert.deepEqual(parseCoordinates('1,85; -76,05'), {lat: 1.85, lon: -76.05});
  assert.deepEqual(parseCoordinates(' 1.85 -76.05 '), {lat: 1.85, lon: -76.05});
  assert.equal(parseCoordinates('Pitalito'), null);
});

test('reads elevations and rejects impossible ones', () => {
  assert.deepEqual(
    ['1500', '1.500', '1,500 m'].map(parseElevation),
    [1500, 1500, 1500],
  );
  assert.ok(
    ['-5', '9000', 'high'].every((t) => Number.isNaN(parseElevation(t))),
  );
});

test('groups municipalities by department in Spanish alphabetical order', () => {
  const groups = groupByDepartment([
    {name: 'PITALITO', department: 'HUILA'},
    {name: 'BOLÍVAR', department: 'VALLE DEL CAUCA'},
    {name: 'ÍQUIRA', department: 'HUILA'},
    {name: 'BOLÍVAR', department: 'CAUCA'},
    {name: 'GARZÓN', department: 'HUILA'},
  ]);
  assert.deepEqual([...groups.keys()], ['CAUCA', 'HUILA', 'VALLE DEL CAUCA']);
  assert.deepEqual(
    groups.get('HUILA')?.map((m) => m.name),
    ['GARZÓN', 'ÍQUIRA', 'PITALITO'],
  );
});

test('finds municipalities without accents, first those that start like it', () => {
  const places = [
    {name: 'PUERTO GARZA', department: 'META'},
    {name: 'ÍQUIRA', department: 'HUILA'},
    {name: 'GARZÓN', department: 'HUILA'},
  ];
  /**
   * Search and give only the names.
   * @param {string} text Search.
   * @return {string[]} Names.
   */
  const find = (text) => searchMunicipalities(places, text).map((m) => m.name);
  assert.deepEqual(find('garz'), ['GARZÓN', 'PUERTO GARZA']);
  assert.deepEqual(find(' iquira '), ['ÍQUIRA']);
  assert.deepEqual(find('huila'), ['GARZÓN', 'ÍQUIRA']);
  assert.deepEqual(find('  '), []);
});

test('the municipality rules: a point stays until another one is chosen', () => {
  const selection = new Selection();
  assert.equal(selection.site, null);
  const pitalito = createMunicipality('PITALITO');
  selection.choose(pitalito);
  assert.equal(selection.department, 'HUILA');
  const seat = {lat: 1.85, lon: -76.05, elevation: 1300, isPlot: false};
  assert.deepEqual(selection.site, seat);
  selection.usePlot({lat: 1.9, lon: -76.1}, null);
  assert.equal(selection.municipality, pitalito);
  // Expect no elevation: that of the seat is not the one of the plot.
  const plot = {lat: 1.9, lon: -76.1, elevation: null, isPlot: true};
  assert.deepEqual(selection.site, plot);
  selection.useSeat();
  assert.deepEqual(selection.site, seat);
  selection.usePlot({lat: 1.9, lon: -76.1}, 1500);
  selection.choose(createMunicipality('GARZÓN', {lat: 2.2}));
  assert.deepEqual(selection.site, {...seat, lat: 2.2});
  assert.ok(selection.hasCrop);
  selection.crop = 'cocoa';
  assert.ok(!selection.hasCrop);
});

test('the default point names its sources', () => {
  for (const {PLOT} of Object.values(MESSAGES)) {
    assert.match(PLOT.seat, /DANE/);
    assert.match(PLOT.intro, /DANE.*SRTM/);
  }
});

test('summarizes periods and rainfall', () => {
  assert.deepEqual(
    formatPeriods({
      first_year: 2007,
      last_year_old_series: 2018,
      last_year: 2025,
    }),
    {old: '2007-2018', new: '2019-2025'},
  );
  assert.equal(sumYearlyRainfall([101, 102]), 200);
  assert.deepEqual([79.4, 84.9, 85].map(convertToTimesInTen), [8, 8, 9]);
});

test('the client turns rejections and network failures into errors with a code', async (t) => {
  const suggestion = {lat: 1.85, lon: -76.05};
  /** @type {Point & {crop: Crop, municipality: string}} */
  const swapped = {
    lat: -76.05,
    lon: 1.85,
    crop: 'coffee',
    municipality: '41551',
  };
  const fetchMock = t.mock.method(
    globalThis,
    'fetch',
    async () =>
      new Response(
        JSON.stringify({
          status: 'invalid_site',
          code: 'swapped_coordinates',
          suggestion,
        }),
      ),
  );
  await assert.rejects(fetchAssessment(swapped), (error) => {
    assert.ok(error instanceof ApiError);
    assert.match(
      explainApiError(error.code, error.suggestion),
      /swapped.*1\.85, -76\.05/,
    );
    return true;
  });
  // Expect the coordinates in the body: servers log the addresses.
  const [address, options] = fetchMock.mock.calls[0].arguments;
  assert.equal(address, '/api/v1/assessment');
  assert.equal(options?.method, 'POST');
  assert.deepEqual(JSON.parse(String(options?.body)), swapped);
  fetchMock.mock.mockImplementation(async () => {
    throw new TypeError('network');
  });
  await assert.rejects(fetchAssessment(swapped), {code: 'unavailable'});
  assert.match(explainApiError('unavailable', null), /could not be loaded/);
});

test('the comparison stores, does not repeat and enforces the limit', () => {
  const data = new Map();
  const list = createComparison(data);
  for (let i = 0; i < LIMIT; i++) {
    assert.equal(list.add('coffee', `0000${i}`), AddResult.ADDED);
  }
  assert.equal(list.add('coffee', '00000'), AddResult.DUPLICATE);
  assert.equal(list.add('coffee', '00009'), AddResult.FULL);
  assert.equal(createComparison(data).get('coffee').length, LIMIT);
  list.remove('coffee', '00000');
  assert.equal(createComparison(data).get('coffee').length, LIMIT - 1);
});

test('each crop has its own comparison', () => {
  const list = createComparison();
  for (let i = 0; i < LIMIT; i++) list.add('coffee', `0000${i}`);
  assert.equal(list.add('cocoa', '00000'), AddResult.ADDED);
  assert.deepEqual(list.get('cocoa'), [{code: '00000', slot: 0}]);
  list.remove('coffee', '00000');
  assert.ok(list.has('cocoa', '00000'));
  assert.ok(!list.has('coffee', '00000'));
});

test('a compared municipality keeps its color when another is removed', () => {
  const list = createComparison();
  for (const code of ['00000', '00001', '00002']) list.add('coffee', code);
  list.remove('coffee', '00000');
  assert.deepEqual(list.get('coffee'), [
    {code: '00001', slot: 1},
    {code: '00002', slot: 2},
  ]);
  list.add('coffee', '00003');
  assert.equal(list.get('coffee').at(-1)?.slot, 0);
});

test('damaged or outdated storage does not break the page', () => {
  const storage = {
    getItem: () => '{bad',
    setItem: () => {
      throw new Error('full');
    },
  };
  const list = new ComparisonList(storage, () => true);
  assert.deepEqual(list.get('coffee'), []);
  list.add('coffee', '00001');
  assert.equal(list.get('coffee').length, 1);
  const stored = {
    coffee: [
      {code: '00001', slot: 2},
      {code: '00002', slot: 2},
      {code: '00001', slot: 3},
      {code: '00003', slot: 9},
      {code: '99999', slot: 0},
      null,
    ],
    cocoa: 'bad',
  };
  const data = new Map([['compared-municipalities', JSON.stringify(stored)]]);
  const valid = new ComparisonList(
    createFakeStorage(data),
    (_, code) => code !== '99999',
  );
  assert.deepEqual(valid.get('coffee'), [{code: '00001', slot: 2}]);
  assert.deepEqual(valid.get('cocoa'), []);
});

/**
 * Create the forecast of a municipality.
 * @param {string} name Name.
 * @param {number} low Lower limit.
 * @param {number} center Central value.
 * @param {number} high Upper limit.
 * @return {{name: string, forecast: YieldForecast}} The forecast.
 */
function createForecast(name, low, center, high) {
  const inner = {inner_low_t_ha: center, inner_high_t_ha: center};
  return {
    name,
    forecast: {
      ...inner,
      year: 2026,
      low_t_ha: low,
      yield_t_ha: center,
      high_t_ha: high,
    },
  };
}

/** @type {ComparisonTest} */
const COMPARISON_TEST = {
  favorite_supported: true,
  floor_supported: true,
  ceiling_supported: true,
  score: 64,
  last_yield_score: 61,
  odds: [
    {min_gap_pct: 0, win_pct: 52, tie_pct: 5, verdict: 'tied'},
    {min_gap_pct: 10, win_pct: 69.9, tie_pct: 3, verdict: 'slight'},
    {min_gap_pct: 40, win_pct: 80, tie_pct: 1, verdict: 'clear'},
  ],
};

test('the comparison names the favorite, the safest and the highest', () => {
  const safe = createForecast('A', 0.9, 1, 1.2);
  const strong = createForecast('B', 0.5, 1.2, 2);
  const {favorite, safest, highest} = compareForecasts(
    [safe, strong],
    COMPARISON_TEST,
  );
  // Expect 6, because 69.9% is not 7 out of 10.
  assert.deepEqual(favorite, {
    first: 'B',
    second: 'A',
    isTied: false,
    times: 6,
  });
  assert.deepEqual(safest, {name: 'A', value: 0.9});
  assert.deepEqual(highest, {name: 'B', value: 2});
  const near = createForecast('C', 0.9, 1.19, 2);
  const close = compareForecasts([safe, strong, near], COMPARISON_TEST);
  assert.equal(close.favorite?.second, 'C');
  assert.ok(close.favorite?.isTied);
  // Expect none, because two that look the same are not told apart.
  assert.equal(close.safest, null);
  assert.equal(close.highest, null);
});

test('the comparison only says what passed the test', () => {
  const pair = [
    createForecast('A', 0.9, 1, 1.2),
    createForecast('B', 0.5, 2, 3),
  ];
  const nothing = {favorite: null, safest: null, highest: null};
  const failed = {
    ...COMPARISON_TEST,
    favorite_supported: false,
    floor_supported: false,
    ceiling_supported: false,
  };
  assert.deepEqual(compareForecasts(pair, failed), nothing);
  assert.deepEqual(compareForecasts(pair, null), nothing);
  assert.deepEqual(compareForecasts([pair[0]], COMPARISON_TEST), nothing);
});

test('the comparison reads well in Spanish before an "i"', () => {
  const {tied} = MESSAGES.es.COMPARISON;
  assert.match(tied('Garzón', 'Íquira'), /Garzón e Íquira /);
  assert.match(tied('Íquira', 'Garzón'), /Íquira y Garzón /);
});

test('the history breaks its line, and only own figures count', () => {
  /** @type {YearRecord[]} */
  const history = [2017, 2018, 2019, 2020, 2021].map((year) => ({
    year,
    yield_t_ha: year === 2020 ? null : 1,
    harvested_ha: 10,
    flag: year === 2018 ? 'copied' : '',
  }));
  assert.equal(countOwnYears(history), 3);
  const scale = createScale({width: 340, height: 230}, METADATA, 2, 1.4);
  const path = buildHistoryPath(history.filter(isKnown), scale, 2018);
  // Expect a line only between 2017 and 2018: the series changes in 2019, and
  // 2020 was discarded.
  assert.equal(path.replace(/[^ML]/g, ''), 'MLMM');
});

test('the scale fits every year and finds the one that is touched', () => {
  const scale = createScale({width: 340, height: 230}, METADATA, 4, 1.4);
  assert.equal(scale.years.at(-1), 2029);
  assert.ok(scale.x(2029) <= scale.right);
  assert.ok((scale.yields.at(-1) ?? 0) >= 1.4);
  for (const year of [2007, 2018, 2026, 2029]) {
    assert.equal(findNearestYear(scale, scale.x(year) + 1), year);
  }
  // Expect more room for the first predicted year than for one of the history.
  const past = scale.x(2025) - scale.x(2024);
  assert.ok(scale.x(2026) - scale.x(2025) > 2 * past);
});

test('a predicted year stays on view, and a past one only meanwhile', () => {
  /** @type {number[]} */
  const drawn = [];
  const state = createYearState(2026, 2025, (year) => drawn.push(year));
  state.point(2026);
  state.point(2027);
  state.point(2010);
  state.point(2010);
  state.leave();
  assert.deepEqual(drawn, [2027, 2010, 2027]);
});

test('every text of the HTML exists', () => {
  const html = readFileSync(
    new URL('../src/index.html', import.meta.url),
    'utf8',
  );
  const keys = [...html.matchAll(/data-text="(\w+)"/g)].map((m) => m[1]);
  assert.deepEqual(keys.sort(), Object.keys(STATIC_TEXT).sort());
  assert.equal(convertToTitleCase('VALLE DEL CAUCA'), 'Valle del Cauca');
  assert.equal(convertToTitleCase('BOGOTÁ, D.C.'), 'Bogotá, D.C.');
});

/**
 * List the names and the kinds of everything inside the texts of a language.
 * @param {unknown} value Texts, or a part of them.
 * @param {string} path Name of the part.
 * @return {string[]} One line per text, function or list item.
 */
function listOutline(value, path = '') {
  if (value === null || typeof value !== 'object') {
    return [`${path}: ${typeof value}`];
  }
  return Object.entries(value)
    .flatMap(([key, child]) => listOutline(child, `${path}.${key}`))
    .sort();
}

test('every language has the same texts', () => {
  for (const messages of Object.values(MESSAGES)) {
    assert.deepEqual(listOutline({...messages}), listOutline({...MESSAGES.en}));
    assert.ok(Object.values(messages.STATIC_TEXT).every(Boolean));
  }
});

test('each language writes numbers and dates in its own way', () => {
  const {es, en} = MESSAGES;
  assert.equal(es.formatNumber(1234.5, 1), '1.234,5');
  assert.equal(en.formatNumber(1234.5, 1), '1,234.5');
  assert.match(es.SOURCES.downloadedOn('2026-12-24'), /24 de diciembre/);
  assert.match(en.SOURCES.downloadedOn('2026-12-24'), /December 24, 2026/);
});

test('the forecast says how often it was right and what is not proven', () => {
  const validation = {
    years: [
      {year: 2026, tested_years: 10, coverage_pct: 79.9},
      {year: 2027, tested_years: 8, coverage_pct: 81},
    ].map((test) => ({
      ...test,
      inner_coverage_pct: 41,
      worst_year: 2017,
      worst_coverage_pct: 39,
      comparison: null,
    })),
    r2_previous_year: 0.26,
    r2_model: 0.22,
    ci_low: -0.17,
    ci_high: 0.16,
  };
  for (const {FORECAST, METHOD, RELIABILITY} of Object.values(MESSAGES)) {
    const text = METHOD.coverage(validation);
    assert.match(text, /2026, 80\s?% \(10 .*2027, 81\s?% \(8 /);
    assert.match(FORECAST.right(8, 79.9), /8 .*10 \(80\s?%\)/);
    assert.match(FORECAST.worst(39), /39\s?%/);
    assert.notEqual(
      RELIABILITY.center(validation),
      RELIABILITY.center({...validation, ci_low: 0.01}),
    );
  }
});

test('the language comes from the link, the last visit or the default', () => {
  const page = 'https://example.com/';
  const storage = createFakeStorage(new Map());
  assert.equal(readLanguage(page, null), 'es');
  assert.equal(readLanguage(`${page}?lang=fr`, storage), 'es');
  storeLanguage('en', storage);
  assert.equal(readLanguage(page, storage), 'en');
  assert.equal(readLanguage(buildAddress(page, 'es'), storage), 'es');
});

/** @fileoverview Tests of the page logic: node --test frontend/tests/app.test.mjs */

/** @import {ComparedSite, Crop, Point} from '../src/types.js' */

import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';

import {ApiError, fetchAssessment} from '../src/clients/backend.js';
import {apiErrorMessage, STATIC_TEXT} from '../src/i18n/en.js';
import {titleCase} from '../src/i18n/format.js';
import {MESSAGES} from '../src/i18n/index.js';
import {
  AddResult,
  ComparisonList,
  LIMIT,
  siteId,
} from '../src/services/comparison_list.js';
import {parseCoordinates, parseElevation} from '../src/services/coordinates.js';
import {
  addressIn,
  readLanguage,
  storeLanguage,
} from '../src/services/language_preference.js';
import {groupByDepartment} from '../src/services/municipality_list.js';
import {periodLabels, yearlyRainfall} from '../src/services/summaries.js';

/**
 * Imitates the storage of the browser.
 * @param {Map<string, string>} data Stored values.
 * @return {Pick<Storage, 'getItem'|'setItem'>} The storage.
 */
function fakeStorage(data) {
  return {
    getItem: (key) => data.get(key) ?? null,
    setItem: (key, value) => {
      data.set(key, value);
    },
  };
}

/**
 * Creates a site to compare.
 * @param {number} lat Latitude, which makes it different from the others.
 * @return {ComparedSite} The site.
 */
function site(lat) {
  return {lat, lon: -75, name: String(lat), crop: 'coffee', elevation: null};
}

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

test('the default location names its sources, and the elevation only when used', () => {
  const place = {name: 'PITALITO', department: 'HUILA'};
  for (const {FORM} of Object.values(MESSAGES)) {
    assert.match(FORM.defaultLocation(place, true), /Pitalito.*DANE.*SRTM/);
    assert.doesNotMatch(FORM.defaultLocation(place, false), /SRTM/);
  }
});

test('summarizes periods and rainfall', () => {
  assert.deepEqual(
    periodLabels({
      first_year: 2007,
      last_year_old_series: 2018,
      last_year: 2025,
    }),
    {old: '2007-2018', new: '2019-2025'},
  );
  assert.equal(yearlyRainfall([101, 102]), 200);
});

test('the client turns rejections and network failures into errors with a code', async (t) => {
  const suggestion = {lat: 1.85, lon: -76.05};
  /** @type {Point & {crop: Crop}} */
  const swapped = {lat: -76.05, lon: 1.85, crop: 'coffee'};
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
      apiErrorMessage(error.code, error.suggestion),
      /swapped.*1\.85, -76\.05/,
    );
    return true;
  });
  // The coordinates go in the body: servers log the addresses.
  const [address, options] = fetchMock.mock.calls[0].arguments;
  assert.equal(address, '/api/v1/assessment');
  assert.equal(options?.method, 'POST');
  assert.deepEqual(JSON.parse(String(options?.body)), swapped);
  fetchMock.mock.mockImplementation(async () => {
    throw new TypeError('network');
  });
  await assert.rejects(fetchAssessment(swapped), {code: 'unavailable'});
  assert.match(apiErrorMessage('unavailable', null), /could not be loaded/);
});

test('the comparison stores, does not repeat and enforces the limit', () => {
  const storage = fakeStorage(new Map());
  const list = new ComparisonList(storage);
  for (let i = 0; i < LIMIT; i++) {
    assert.equal(list.add(site(i)), AddResult.ADDED);
  }
  assert.equal(list.add(site(0)), AddResult.DUPLICATE);
  assert.equal(list.add(site(9)), AddResult.FULL);
  assert.equal(new ComparisonList(storage).sites.length, LIMIT);
  list.remove(siteId(site(0)));
  assert.equal(new ComparisonList(storage).sites.length, LIMIT - 1);
});

test('a compared site keeps its color when another one is removed', () => {
  const list = new ComparisonList(null);
  for (const lat of [0, 1, 2]) list.add(site(lat));
  list.remove(siteId(site(0)));
  assert.deepEqual(
    list.sites.map(({name, slot}) => [name, slot]),
    [
      ['1', 1],
      ['2', 2],
    ],
  );
  list.add(site(3));
  assert.equal(list.sites.at(-1)?.slot, 0);
  // Those of earlier visits had no color.
  const old = JSON.stringify([site(5), site(6)]);
  const stored = fakeStorage(new Map([['compared-sites-v2', old]]));
  const slots = new ComparisonList(stored).sites.map(({slot}) => slot);
  assert.deepEqual(slots, [0, 1]);
});

test('damaged storage does not break the page', () => {
  const storage = {
    getItem: () => '{bad',
    setItem: () => {
      throw new Error('full');
    },
  };
  const list = new ComparisonList(storage);
  assert.deepEqual(list.sites, []);
  list.add(site(1));
  assert.equal(list.sites.length, 1);
});

test('every text of the HTML exists', () => {
  const html = readFileSync(
    new URL('../src/index.html', import.meta.url),
    'utf8',
  );
  const keys = [...html.matchAll(/data-text="(\w+)"/g)].map((m) => m[1]);
  assert.deepEqual(keys.sort(), Object.keys(STATIC_TEXT).sort());
  assert.equal(titleCase('VALLE DEL CAUCA'), 'Valle del Cauca');
  assert.equal(titleCase('BOGOTÁ, D.C.'), 'Bogotá, D.C.');
});

/**
 * Lists the names and the kinds of everything inside the texts of a language.
 * @param {unknown} value Texts, or a part of them.
 * @param {string} path Name of the part.
 * @return {string[]} One line per text, function or list item.
 */
function outline(value, path = '') {
  if (value === null || typeof value !== 'object') {
    return [`${path}: ${typeof value}`];
  }
  return Object.entries(value)
    .flatMap(([key, child]) => outline(child, `${path}.${key}`))
    .sort();
}

test('every language has the same texts', () => {
  for (const messages of Object.values(MESSAGES)) {
    assert.deepEqual(outline({...messages}), outline({...MESSAGES.en}));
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
    })),
    r2_previous_year: 0.26,
    r2_model: 0.22,
    ci_low: -0.17,
    ci_high: 0.16,
  };
  for (const {FORECAST} of Object.values(MESSAGES)) {
    const text = FORECAST.coverage(validation);
    assert.match(text, /2026, 80% \(10 .*2027, 81% \(8 /);
    const values = {
      year: 2027,
      low_t_ha: 1,
      inner_low_t_ha: 1.1,
      yield_t_ha: 1.2,
      inner_high_t_ha: 1.3,
      high_t_ha: 1.4,
    };
    const row = FORECAST.row(values, validation.years[1]);
    assert.equal(row.length, FORECAST.headers.length);
    assert.equal(row[0], '2027');
    assert.deepEqual(row.slice(3), ['81%', '39%']);
    assert.notEqual(
      FORECAST.againstPreviousYear(validation),
      FORECAST.againstPreviousYear({...validation, ci_low: 0.01}),
    );
  }
});

test('the language comes from the link, the last visit or the default', () => {
  const page = 'https://example.com/';
  const storage = fakeStorage(new Map());
  assert.equal(readLanguage(page, null), 'es');
  assert.equal(readLanguage(`${page}?lang=fr`, storage), 'es');
  storeLanguage('en', storage);
  assert.equal(readLanguage(page, storage), 'en');
  assert.equal(readLanguage(addressIn(page, 'es'), storage), 'es');
});

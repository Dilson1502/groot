/** @fileoverview Tests of the page logic: node --test frontend/tests/app.test.mjs */

/** @import {ComparedSite, Crop, Point} from '../src/types.js' */

import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';

import {ApiError, fetchAssessment} from '../src/clients/backend.js';
import {apiErrorMessage, STATIC_TEXT, titleCase} from '../src/i18n/en.js';
import {
  AddResult,
  ComparisonList,
  LIMIT,
  siteId,
} from '../src/services/comparison_list.js';
import {parseCoordinates, parseElevation} from '../src/services/coordinates.js';
import {MunicipalityIndex} from '../src/services/municipality_index.js';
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

test('finds municipalities without accents and reports ambiguous names', () => {
  const index = new MunicipalityIndex([
    {name: 'BOLÍVAR', department: 'CAUCA'},
    {name: 'BOLÍVAR', department: 'VALLE DEL CAUCA'},
    {name: 'PITALITO', department: 'HUILA'},
  ]);
  assert.equal(index.find('pitalito, Huila').length, 1);
  assert.equal(index.find('Bolivar').length, 2);
  assert.equal(index.find('Bolívar, Cauca')[0].department, 'CAUCA');
  assert.deepEqual(index.find('Atlantis'), []);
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
  assert.equal(
    fetchMock.mock.calls[0].arguments[0],
    '/api/v1/assessment?lat=-76.05&lon=1.85&crop=coffee',
  );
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
});

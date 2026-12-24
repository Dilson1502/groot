/**
 * @fileoverview Result of a query: the verdict first, then what is known of the place.
 */

import {
  CHARTS, CLIMATE_CARD, ELEVATION_CARD, formatNumber, HISTORY_CARD, RESULT, SUITABILITY,
  SUITABILITY_CARD,
} from '../i18n/es.js';
import {periodLabels, PERIODS, yearlyRainfall} from '../services/summaries.js';
import {historyChart, rainfallChart} from './charts.js';
import {h, table} from './dom.js';

const UPRA_URL = 'https://sipra.upra.gov.co/nacional';
/** Closer than this, the site is the municipal seat itself. */
const SEAT_DISTANCE_KM = 0.5;

/** Verdict of a classified zone. */
function classifiedVerdict({zone, crop}, metadata) {
  const labels = periodLabels(metadata);
  const parts = [
    h('p', {class: `zone-class zone-${zone.all.yield_class}`},
        h('span', {class: 'swatch', 'aria-hidden': 'true'}), RESULT.zone(zone.all.yield_class)),
    h('p', {}, RESULT.usualRange(metadata.neighbors, crop, zone.all)),
    h('div', {class: 'table-scroll table-tight'}, table(RESULT.periodHeaders,
        PERIODS.filter((p) => zone[p]).map((p) => RESULT.periodRow(labels[p], zone[p])))),
  ];
  const [before, after] = PERIODS.map((p) => zone[p]?.yield_class);
  if (before && after && before !== after) {
    parts.push(h('p', {class: 'note'}, RESULT.classChanged(
        before, after, labels, metadata.last_year_old_series + 1)));
  }
  if (!metadata.crops[crop].level_supported) {
    parts.push(h('p', {class: 'note'}, RESULT.levelNotSupported));
  }
  return parts;
}

/** Verdict, by status of the assessment. */
function verdict(assessment, metadata) {
  const {status, crop, nearest_with_crop: nearest} = assessment;
  if (status === 'classified') return classifiedVerdict(assessment, metadata);
  const [title, detail] = status === 'too_far' ?
      [RESULT.tooFar, RESULT.tooFarDetail(crop, nearest, metadata.max_distance_km)] :
      [RESULT.notSupported(crop), RESULT.notSupportedDetail(crop)];
  return [h('p', {class: 'zone-class'}, title), h('p', {}, detail)];
}

/** Official suitability of the municipality. */
function suitabilityCard({municipality, crop_record: record}) {
  const shares = record?.suitability_pct;
  return h('section', {class: 'card'}, h('h3', {}, SUITABILITY_CARD.title),
      shares ? [
        h('p', {}, SUITABILITY_CARD.intro(municipality)),
        h('ul', {class: 'suitability'}, Object.entries(SUITABILITY).map(([key, text]) =>
          h('li', {}, h('span', {}, text),
              h('span', {class: 'track', 'aria-hidden': 'true'},
                  h('span', {class: 'fill', style: `width:${shares[key]}%`})),
              h('strong', {}, `${formatNumber(shares[key], 1)} %`)))),
      ] : h('p', {}, SUITABILITY_CARD.missing),
      h('p', {}, SUITABILITY_CARD.anyClass,
          h('a', {href: UPRA_URL, target: '_blank', rel: 'noopener'}, SUITABILITY_CARD.link),
          '.'));
}

/** Elevation of the neighboring municipalities and of the plot. */
function elevationCard({neighbor_elevation: range}, elevation) {
  if (!range) return null;
  return h('section', {class: 'card'}, h('h3', {}, ELEVATION_CARD.title),
      h('p', {}, ELEVATION_CARD.neighbors(range)),
      Number.isFinite(elevation) ? h('p', {}, ELEVATION_CARD.site(elevation, range)) : null);
}

/** Rainfall and temperature trend. */
function climateCard({municipality, monthly_rainfall_mm: rainfall, warming}, metadata) {
  return h('section', {class: 'card'}, h('h3', {}, CLIMATE_CARD.title),
      rainfall ? [h('p', {}, CLIMATE_CARD.rainfall(municipality, yearlyRainfall(rainfall))),
        rainfallChart(rainfall)] : null,
      warming ? [h('p', {}, CLIMATE_CARD.warming(warming, metadata)),
        h('p', {class: 'note'}, CLIMATE_CARD.notAProjection)] : null);
}

/** Yearly history and data quality. */
function historyCard({municipality, crop, crop_record: record}, metadata) {
  const hasYields = record?.history.some((r) => r.yield_t_ha !== null);
  return h('section', {class: 'card card-wide'}, h('h3', {}, HISTORY_CARD.title),
      hasYields ? [
        h('p', {}, h('strong', {}, HISTORY_CARD.quality),
            HISTORY_CARD.qualityDetail(record.quality)),
        historyChart(record.history, CHARTS.historyTitle(crop, municipality), metadata),
        h('p', {class: 'note'}, HISTORY_CARD.seriesBreak(metadata.last_year_old_series + 1)),
      ] : h('p', {}, HISTORY_CARD.missing(crop)));
}

/**
 * Complete result of a site.
 * @param {!Object} assessment Answer of the API.
 * @param {{name: string, elevation: ?number}} site
 * @param {!Object} metadata
 * @param {function()} onCompare
 * @return {!Array<!Node>}
 */
export function resultView(assessment, site, metadata, onCompare) {
  const {municipality, crop} = assessment;
  const isSeat = municipality.distance_km < SEAT_DISTANCE_KM;
  return [
    h('div', {class: 'verdict'},
        h('h2', {}, RESULT.title(crop, site.name)), verdict(assessment, metadata),
        h('p', {class: 'help'},
            isSeat ? RESULT.isSeat(municipality) : RESULT.nearestSeat(municipality)),
        h('button', {type: 'button', onclick: onCompare}, RESULT.addToComparison)),
    h('div', {class: 'cards'}, suitabilityCard(assessment),
        elevationCard(assessment, site.elevation), climateCard(assessment, metadata),
        historyCard(assessment, metadata)),
  ];
}

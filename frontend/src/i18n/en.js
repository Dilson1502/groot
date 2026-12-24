/**
 * @fileoverview Every text of the page, in English.
 *
 * To offer another language, copy this file, translate it and import it in
 * `main.js` and in the components.
 */

/**
 * @import {
 *   Accuracy, Contribution, Crop, ElevationRange, Metadata, NearbyMunicipality,
 *   Period, PeriodZone, Place, Point, Quality, SuitabilityClass, Warming,
 *   YieldClass,
 * } from '../types.js'
 */

const LOCALE = 'en-US';
/** The names of the places are in Spanish. */
const PLACE_LOCALE = 'es';

/**
 * Texts of `index.html`, by the value of their `data-text` attribute.
 * @type {Record<string, string>}
 */
export const STATIC_TEXT = {
  pageTitle: 'Coffee and cocoa zones in Colombia',
  skipToResult: 'Skip to the result',
  heading: 'How well does this zone yield?',
  intro:
    'Historical coffee and cocoa yields by municipality in Colombia, for ' +
    'people about to plant and their advisers.',
  cropLegend: 'Crop',
  coffeeOption: 'Coffee',
  cocoaOption: 'Cocoa',
  siteLabel: 'Coordinates or municipality',
  siteHelp:
    'Latitude and longitude, or the name of the municipality. You can also ' +
    'touch the map.',
  elevationLabel: 'Elevation of the plot in meters (optional)',
  submit: 'Check',
  comparisonTitle: 'Compare sites',
  reliabilityTitle: 'How reliable is this?',
  adviceTitle: 'Before planting',
  advice:
    'This page describes what has happened in the zone. It does not say what ' +
    'will happen in your plot, nor does it recommend investing. Before ' +
    'deciding, ask for a technical visit, have the soil analyzed and confirm ' +
    'the legal use of the land with the town hall or the environmental ' +
    'authority.',
  sourcesTitle: 'Sources',
};

/**
 * Writes a number in the local format.
 * @param {number} value Number.
 * @param {number} decimals Digits after the decimal point.
 * @return {string} The formatted number.
 */
export function formatNumber(value, decimals = 0) {
  return value.toLocaleString(LOCALE, {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
    signDisplay: 'negative', // Avoids "-0.00".
  });
}

/**
 * Turns the uppercase name of a place into title case.
 * @param {string} text Name in capitals.
 * @return {string} Name in title case.
 */
export function titleCase(text) {
  const minor = new Set(['de', 'del', 'la', 'las', 'los', 'el', 'y']);
  const words = text.toLocaleLowerCase(PLACE_LOCALE).split(' ');
  const titled = words.map((word, i) => {
    if (i && minor.has(word)) return word;
    return word.replace(/^[^\p{L}]*\p{L}/u, (start) =>
      start.toLocaleUpperCase(PLACE_LOCALE),
    );
  });
  return titled.join(' ');
}

/**
 * Writes the full name of a municipality.
 * @param {Place} municipality Municipality.
 * @return {string} Name and department.
 */
export function placeName({name, department}) {
  return `${titleCase(name)}, ${titleCase(department)}`;
}

/**
 * Writes a yield with its unit.
 * @param {number} value Yield.
 * @return {string} Text such as "1.05 t/ha".
 */
function tons(value) {
  return `${formatNumber(value, 2)} t/ha`;
}

/**
 * Writes a value with its interval.
 * @param {number} value Value.
 * @param {number} low Lower end.
 * @param {number} high Upper end.
 * @return {string} The value and, in brackets, the interval.
 */
function interval(value, low, high) {
  const [middle, start, end] = [value, low, high].map((v) =>
    formatNumber(v, 2),
  );
  return `${middle} (95% interval: ${start} to ${end})`;
}

/** @type {Record<Crop, string>} */
export const CROP = {coffee: 'coffee', cocoa: 'cocoa'};

/** @type {Record<YieldClass, string>} */
export const YIELD_CLASS = {low: 'low', medium: 'medium', high: 'high'};

/** @type {Record<SuitabilityClass, string>} */
export const SUITABILITY = {
  high: 'High',
  medium: 'Medium',
  low: 'Low',
  unsuitable: 'Unsuitable',
  excluded: 'Legally excluded',
};

/** @type {Record<Quality, string>} */
export const QUALITY = {
  good: 'good',
  fair: 'fair',
  low: 'low',
  insufficient: 'insufficient',
};

/** @type {Record<Quality, string>} */
const QUALITY_DETAIL = {
  good:
    'Good: less than a quarter of the years are copied, adjusted or ' +
    'discarded.',
  fair:
    'Fair: between a quarter and half of the years are copied, adjusted or ' +
    'discarded.',
  low: 'Low: half of the years or more are copied, adjusted or discarded.',
  insufficient: 'Insufficient: there are fewer than five years of data.',
};

/**
 * Meaning of the flags that keep a value; the empty one is the usual case.
 * @type {Record<string, string>}
 */
export const RECORD_FLAG = {
  '': 'Own figure for the year',
  'copied': 'Repeats the yield of the previous year',
  'adjusted': 'Adjusted by the same factor as almost the whole country',
};

/**
 * Reasons to discard a record.
 * @type {Record<string, string>}
 */
export const DISCARD_REASON = {
  no_harvest: 'Discarded: no harvested area',
  no_production: 'Discarded: no production',
  scale_error: 'Discarded: yields multiplied by 10 in the department',
  above_maximum: 'Discarded: yield too high to be real',
};

/** @type {Record<string, string>} */
const SOURCE = {
  eva_old: 'EVA 2007-2018, Ministry of Agriculture',
  eva_new: 'EVA since 2019, UPRA',
  suitability_coffee: 'Suitability for coffee, UPRA',
  suitability_cocoa: 'Suitability for cocoa, UPRA',
  municipalities: 'Municipalities (DIVIPOLA), DANE',
  temperature: 'Temperature, NASA POWER',
  rainfall: 'Rainfall, CHIRPS v3',
  elevation: 'SRTM elevation, OpenTopoData',
  outline: 'Country outline, Natural Earth',
};

export const FORM = {
  emptySite: 'Enter coordinates or a municipality, or touch the map.',
  unknownSite:
    'We could not find that site. Enter the municipality as it appears in ' +
    'the list, or latitude and longitude, for example 1.85, -76.05.',
  /**
   * Asks for the department.
   * @param {Place[]} matches Municipalities with the same name.
   * @return {string} The message.
   */
  ambiguousSite(matches) {
    const names = matches.map(placeName).join('; ');
    return (
      `There are ${matches.length} municipalities with that name. Add the ` +
      `department: ${names}.`
    );
  },
  /**
   * Explains the valid elevations.
   * @param {number} max Highest elevation.
   * @return {string} The message.
   */
  invalidElevation(max) {
    return (
      'The elevation must be a number between 0 and ' +
      `${formatNumber(max)} meters.`
    );
  },
};

const OUTSIDE_COLOMBIA =
  'That point is outside Colombia. Enter latitude and longitude, for ' +
  'example 1.85, -76.05.';
const UNAVAILABLE = 'The data could not be loaded. Try again in a moment.';

/**
 * Explains an error of the API.
 * @param {string} code Code of the error.
 * @param {Point|null} suggestion Point the person may have meant.
 * @return {string} The message.
 */
export function apiErrorMessage(code, suggestion) {
  if (code === 'outside_colombia') return OUTSIDE_COLOMBIA;
  if (!suggestion) return UNAVAILABLE;
  const point = `${suggestion.lat}, ${suggestion.lon}`;
  if (code === 'swapped_coordinates') {
    return `They seem to be swapped: latitude goes first. Try ${point}.`;
  }
  if (code === 'positive_longitude') {
    return `In Colombia the longitude is negative. Try ${point}.`;
  }
  return UNAVAILABLE;
}

export const MAP = {
  /**
   * Describes the map.
   * @param {number} count Municipalities shown.
   * @param {Crop} crop Crop.
   * @return {string} The caption.
   */
  caption(count, crop) {
    return (
      `Map of Colombia. Each dot is one of the ${count} municipalities with ` +
      `${CROP[crop]} data. Touch a place to check it.`
    );
  },
};

export const RESULT = {
  /**
   * Titles a site.
   * @param {Crop} crop Crop.
   * @param {string} site Name of the site.
   * @return {string} The title.
   */
  title(crop, site) {
    return `${titleCase(CROP[crop])} in ${site}`;
  },
  /**
   * Names the class of a zone.
   * @param {YieldClass} yieldClass Class.
   * @return {string} The verdict.
   */
  zone(yieldClass) {
    return `${titleCase(YIELD_CLASS[yieldClass])}-yield zone`;
  },
  /**
   * Describes the yields around a site.
   * @param {number} count Number of neighbors.
   * @param {Crop} crop Crop.
   * @param {PeriodZone} zone Yields of the neighbors.
   * @return {string} A paragraph.
   */
  usualRange(count, crop, zone) {
    const low = formatNumber(zone.low_t_ha, 2);
    return (
      `In the ${count} nearest municipalities with ${CROP[crop]}, yields ` +
      `have usually been between ${low} and ${tons(zone.high_t_ha)}. The ` +
      `national average is ${tons(zone.national_t_ha)}.`
    );
  },
  periodHeaders: ['In t/ha', 'Zone', 'Mean', 'Range', 'Country'],
  /**
   * Builds the row of a period.
   * @param {string} label Years.
   * @param {PeriodZone} zone Yields of the neighbors.
   * @return {string[]} Cells.
   */
  periodRow(label, zone) {
    const {mean_t_ha: mean, national_t_ha: national} = zone;
    const range = [zone.low_t_ha, zone.high_t_ha];
    return [
      label,
      YIELD_CLASS[zone.yield_class],
      formatNumber(mean, 2),
      range.map((v) => formatNumber(v, 2)).join(' to '),
      formatNumber(national, 2),
    ];
  },
  /**
   * Warns about a change of class.
   * @param {YieldClass} before Class in the old period.
   * @param {YieldClass} after Class in the new period.
   * @param {Record<Period, string>} labels Years of each period.
   * @param {number} changeYear Year in which the reporting system changed.
   * @return {string} A paragraph.
   */
  classChanged(before, after, labels, changeYear) {
    return (
      `The class of the zone changed: it was ${YIELD_CLASS[before]} in ` +
      `${labels.old} and is ${YIELD_CLASS[after]} in ${labels.new}. The way ` +
      `of reporting the data also changed in ${changeYear}, so the change ` +
      'may not be real.'
    );
  },
  levelNotSupported:
    'The class ranks zones with moderate accuracy. The tons describe what ' +
    'the neighboring municipalities reported; they do not predict your ' +
    'harvest.',
  tooFar: 'No data nearby',
  /**
   * Explains why a remote site has no class.
   * @param {Crop} crop Crop.
   * @param {NearbyMunicipality} nearest Nearest municipality with the crop.
   * @param {number} maxKm Farthest distance that is classified.
   * @return {string} A paragraph.
   */
  tooFarDetail(crop, nearest, maxKm) {
    const distance = formatNumber(nearest.distance_km);
    return (
      `The nearest municipality with ${CROP[crop]} is ${placeName(nearest)}, ` +
      `${distance} km away. Beyond ${maxKm} km we do not classify the zone, ` +
      'because nothing that was observed represents it.'
    );
  },
  /**
   * Titles a crop without classes.
   * @param {Crop} crop Crop.
   * @return {string} The verdict.
   */
  notSupported(crop) {
    return `No prediction for ${CROP[crop]}`;
  },
  /**
   * Explains why a crop has no classes.
   * @param {Crop} crop Crop.
   * @return {string} A paragraph.
   */
  notSupportedDetail(crop) {
    return (
      'When we tested the method with data from later years, the neighboring ' +
      `municipalities did not tell which zones yield more ${CROP[crop]}. ` +
      'That is why we do not show a class. What is known about the ' +
      'municipality is below.'
    );
  },
  /**
   * Tells that the site is a municipal seat.
   * @param {Place} municipality Municipality.
   * @return {string} A sentence.
   */
  isSeat(municipality) {
    return `Municipal seat of ${placeName(municipality)}.`;
  },
  /**
   * Tells which municipal seat is the nearest.
   * @param {NearbyMunicipality} municipality Municipality.
   * @return {string} A paragraph.
   */
  nearestSeat(municipality) {
    const distance = formatNumber(municipality.distance_km);
    return (
      `The nearest municipal seat is ${placeName(municipality)}, ` +
      `${distance} km away. If your plot belongs to another municipality, ` +
      'search for it by name.'
    );
  },
  addToComparison: 'Add to the comparison',
};

export const SUITABILITY_CARD = {
  title: 'Official suitability (UPRA)',
  /**
   * Introduces the classes.
   * @param {Place} municipality Municipality.
   * @return {string} A sentence.
   */
  intro(municipality) {
    return `Share of the territory of ${titleCase(municipality.name)} in each class:`;
  },
  missing: 'UPRA does not publish the suitability of this municipality.',
  anyClass: 'Your plot may be in any of those classes. ',
  link: 'Check the exact point on the UPRA map',
};

export const ELEVATION_CARD = {
  title: 'Elevation',
  /**
   * Describes the elevation of the neighbors.
   * @param {ElevationRange} range Lowest and highest elevation.
   * @return {string} A sentence.
   */
  neighbors({min_m: min, max_m: max}) {
    return (
      'The seats of the neighboring municipalities are between ' +
      `${formatNumber(min)} and ${formatNumber(max)} m above sea level.`
    );
  },
  /**
   * Compares the plot with the neighbors.
   * @param {number} elevation Elevation of the plot.
   * @param {ElevationRange} range Lowest and highest elevation.
   * @return {string} One or two sentences.
   */
  site(elevation, {min_m: min, max_m: max}) {
    const plot = `Your plot, at ${formatNumber(elevation)} m, is`;
    const worse = 'The data of the zone represent it less well.';
    if (elevation < min) return `${plot} below all of them. ${worse}`;
    if (elevation > max) return `${plot} above all of them. ${worse}`;
    return `${plot} within that range.`;
  },
};

export const CLIMATE_CARD = {
  title: 'Rainfall and temperature',
  /**
   * Describes the yearly rainfall.
   * @param {Place} municipality Municipality.
   * @param {number} total Millimeters.
   * @return {string} A sentence.
   */
  rainfall(municipality, total) {
    const name = titleCase(municipality.name);
    return `It rains about ${formatNumber(total)} mm a year in ${name}.`;
  },
  /**
   * Describes the observed warming.
   * @param {Warming} warming Trend.
   * @param {Metadata} metadata Years and parameters.
   * @return {string} A paragraph.
   */
  warming({degrees_c: degrees, equivalent_m: meters, years}, metadata) {
    const {first_climate_year: first, last_year: last} = metadata;
    const rate = formatNumber(Math.abs(degrees), 1);
    const change = formatNumber(Math.abs(meters));
    const lapse = formatNumber(metadata.lapse_rate_c_per_km);
    return (
      `Between ${first} and ${last}, the temperature has ` +
      `${degrees >= 0 ? 'risen' : 'fallen'} at a rate of ${rate} °C every ` +
      `${years} years. That equals planting about ${change} m ` +
      `${degrees >= 0 ? 'lower' : 'higher'}, because the temperature changes ` +
      `about ${lapse} °C every 1,000 m.`
    );
  },
  notAProjection:
    'This is the trend already observed, not a climate projection.',
};

export const HISTORY_CARD = {
  title: 'History of the municipality',
  quality: 'Data quality. ',
  /**
   * Explains the quality label.
   * @param {Quality} quality Label.
   * @return {string} A sentence.
   */
  qualityDetail(quality) {
    return QUALITY_DETAIL[quality];
  },
  /**
   * Explains the vertical line of the chart.
   * @param {number} year Year in which the reporting system changed.
   * @return {string} A sentence.
   */
  seriesBreak(year) {
    return (
      `The vertical line marks the change of reporting system in ${year}: ` +
      'the two parts are not fully comparable.'
    );
  },
  /**
   * Tells that there is no history.
   * @param {Crop} crop Crop.
   * @return {string} A sentence.
   */
  missing(crop) {
    return `There are no ${CROP[crop]} records in this municipality.`;
  },
};

export const CHARTS = {
  showTable: 'Show the data as a table',
  months: [
    'Jan',
    'Feb',
    'Mar',
    'Apr',
    'May',
    'Jun',
    'Jul',
    'Aug',
    'Sep',
    'Oct',
    'Nov',
    'Dec',
  ],
  /**
   * Titles the history.
   * @param {Crop} crop Crop.
   * @param {Place} municipality Municipality.
   * @return {string} The title.
   */
  historyTitle(crop, municipality) {
    const name = titleCase(municipality.name);
    return `${titleCase(CROP[crop])} yield in ${name}, t/ha`;
  },
  historyHeaders: ['Year', 't/ha', 'Hectares', 'Quality'],
  /**
   * Describes a year.
   * @param {{year: number, yield_t_ha: number, flag: string}} record Record.
   * @return {string} Yield and quality.
   */
  historyDetail({year, yield_t_ha: value, flag}) {
    return `${year}: ${tons(value)}. ${RECORD_FLAG[flag]}.`;
  },
  noValue: 'no data',
  rainfallTitle: 'Mean rainfall of each month, in millimeters',
  rainfallHeaders: ['Month', 'mm'],
};

export const COMPARISON = {
  empty: 'Check a site and use “Add to the comparison” to see it here.',
  duplicate: 'That site is already in the comparison.',
  /**
   * Explains the limit.
   * @param {number} limit Highest number of sites.
   * @return {string} The message.
   */
  full(limit) {
    return (
      `Only ${limit} sites can be compared at once. Remove one to add ` +
      'another.'
    );
  },
  /**
   * Confirms that a site was added.
   * @param {number} count Sites in the list.
   * @param {number} limit Highest number of sites.
   * @return {string} The message.
   */
  added(count, limit) {
    return `Added. You have ${count} of ${limit}.`;
  },
  removed: 'Site removed.',
  remove: 'Remove',
  /**
   * Names the button for screen readers.
   * @param {string} site Name of the site.
   * @return {string} The label.
   */
  removeLabel(site) {
    return `Remove ${site} from the comparison`;
  },
  tooFar: 'no data nearby',
  notSupported: 'no prediction',
  notEnoughData: 'not enough data',
  missing: 'no data',
  /**
   * Summarizes a zone.
   * @param {PeriodZone} zone Yields of the neighbors.
   * @return {string} Class and mean yield.
   */
  zone({yield_class: yieldClass, mean_t_ha: mean}) {
    return `${YIELD_CLASS[yieldClass]} (${tons(mean)})`;
  },
  suitability: 'High or medium suitability',
  rainfall: 'Yearly rainfall',
  /**
   * Writes the rainfall.
   * @param {number} total Millimeters.
   * @return {string} The value with its unit.
   */
  rainfallValue(total) {
    return `${formatNumber(total)} mm`;
  },
  temperature: 'Temperature',
  /**
   * Writes the warming.
   * @param {Warming} warming Trend.
   * @return {string} Degrees and period.
   */
  temperatureValue({degrees_c: degrees, years}) {
    const sign = degrees >= 0 ? '+' : '';
    return `${sign}${formatNumber(degrees, 1)} °C every ${years} years`;
  },
  quality: 'Data quality',
};

export const RELIABILITY = {
  shown: 'We show the zone class. ',
  notShown: 'We do not show a zone class. ',
  /**
   * Describes how well the method ranks zones.
   * @param {Accuracy} accuracy Accuracy in unseen municipalities.
   * @param {Record<Period, string>} labels Years of each period.
   * @return {string} A paragraph.
   */
  ranking(accuracy, labels) {
    const {spearman_ci_low: low, spearman_ci_high: high} = accuracy;
    return (
      `We trained with ${labels.old} and tested with ${labels.new}, on ` +
      'municipalities that the method had not seen. The correlation between ' +
      'the predicted and the actual order was ' +
      `${interval(accuracy.spearman, low, high)}; 1 would be perfect and 0, ` +
      'chance.'
    );
  },
  /**
   * Describes the zones marked as high and as low.
   * @param {Accuracy} accuracy Accuracy in unseen municipalities.
   * @return {string} A paragraph.
   */
  terciles(accuracy) {
    const correct = formatNumber(accuracy.pct_high_correct);
    const high = formatNumber(accuracy.high_tercile, 2);
    const low = formatNumber(accuracy.low_tercile, 2);
    return (
      `Of the municipalities marked as high, ${correct}% really were; by ` +
      `chance it would be 33%. On average they yielded ${high} times the ` +
      `national mean, against ${low} for those marked as low.`
    );
  },
  /**
   * Describes what climate adds to the model.
   * @param {Contribution} contribution Change in R².
   * @return {string} A sentence.
   */
  climate(contribution) {
    const {ci_low: low, ci_high: high} = contribution;
    const before = formatNumber(contribution.r2_without, 2);
    const after = formatNumber(contribution.r2_with, 2);
    return (
      'The climate of the year changed the accuracy of the model (R²) from ' +
      `${before} to ${after}, a change between ${formatNumber(low, 2)} and ` +
      `${formatNumber(high, 2)}.`
    );
  },
  dataProblems:
    'Many municipalities report figures copied from the previous year or ' +
    'adjusted by a single factor. These are problems of the source data: we ' +
    'flag them, but they cannot be corrected. The data are municipal ' +
    'averages; within a municipality there are very different plots.',
};

export const SOURCES = {
  /**
   * Names a source.
   * @param {string} id Identifier.
   * @return {string} The name, or the identifier when it is unknown.
   */
  name(id) {
    return SOURCE[id] ?? id;
  },
  /**
   * Tells when a source was downloaded.
   * @param {string} date Date as YYYY-MM-DD.
   * @return {string} End of the sentence that starts with the name.
   */
  downloadedOn(date) {
    const day = new Date(date).toLocaleDateString(LOCALE, {
      dateStyle: 'long',
      timeZone: 'UTC',
    });
    return `, downloaded on ${day}`;
  },
};

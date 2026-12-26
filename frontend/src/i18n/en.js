/**
 * @fileoverview Every text of the page, in English. The other languages have
 * the same exports.
 */

import {formatDate, numberFormatter, placeName, titleCase} from './format.js';

/**
 * @import {
 *   Accuracy, Contribution, Crop, ElevationRange, ForecastValidation, ForecastYear, Metadata, NearbyMunicipality,
 *   Period, PeriodZone, Place, Point, Quality, SuitabilityClass, Warming,
 *   YieldClass, YieldForecast,
 * } from '../types.js'
 */

const LOCALE = 'en-US';

/**
 * Texts of `index.html`, by the value of their `data-text` attribute.
 * @type {Record<string, string>}
 */
export const STATIC_TEXT = {
  pageTitle: 'Coffee and cocoa zones in Colombia',
  skipToResult: 'Skip to the result',
  heading: 'How well does this zone yield?',
  intro:
    'Historical coffee and cocoa yields by municipality in Colombia, and ' +
    'their forecast for the next years, for people about to plant and their ' +
    'advisers.',
  cropLegend: 'Crop',
  coffeeOption: 'Coffee',
  cocoaOption: 'Cocoa',
  departmentLabel: 'Department',
  departmentPlaceholder: 'Choose a department',
  municipalityLabel: 'Municipality',
  municipalityPlaceholder: 'Choose a municipality',
  siteHelp: 'You can also touch the map.',
  exactLocationLegend: 'Exact location (optional)',
  coordinatesLabel: 'Latitude and longitude',
  elevationLabel: 'Elevation in meters',
  submit: 'Check',
  comparisonTitle: 'Compare sites',
  reliabilityTitle: 'How reliable is this?',
  adviceTitle: 'Before planting',
  advice:
    'This page describes what has happened in the zone and gives a possible ' +
    'range for the next year in the municipality. It does not say what ' +
    'will happen in your plot, nor does it recommend investing. Before ' +
    'deciding, ask for a technical visit, have the soil analyzed and confirm ' +
    'the legal use of the land with the town hall or the environmental ' +
    'authority.',
  sourcesTitle: 'Sources',
};

/** Writes a number, with the decimals that are asked for. */
export const formatNumber = numberFormatter(LOCALE);

/**
 * Writes a yield with its unit.
 * @param {number} value Yield.
 * @return {string} Text such as "1.05 t/ha".
 */
function tons(value) {
  return `${formatNumber(value, 2)} t/ha`;
}

/**
 * Writes two yields without their unit.
 * @param {number} low Lower one.
 * @param {number} high Higher one.
 * @return {string} The range.
 */
export function formatRange(low, high) {
  return `${formatNumber(low, 2)} to ${formatNumber(high, 2)}`;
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
  emptySite: 'Choose a municipality, enter coordinates or touch the map.',
  invalidCoordinates:
    'We could not read the coordinates. Enter latitude and longitude, for ' +
    'example 1.85, -76.05.',
  /**
   * Tells what the default location is and where it comes from.
   * @param {Place} municipality Chosen municipality.
   * @param {boolean} withElevation Whether the elevation is the default too.
   * @return {string} A paragraph.
   */
  defaultLocation(municipality, withElevation) {
    const elevation = withElevation
      ? ' The elevation is from SRTM, through OpenTopoData.'
      : '';
    return (
      `By default we use the municipal seat of ${placeName(municipality)}, ` +
      'which is its main town and not your plot. The coordinates are from ' +
      `DIVIPOLA, by DANE.${elevation} If you know those of your plot, enter ` +
      'them here.'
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
    return `No zone class for ${CROP[crop]}`;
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
      'choose it in the list.'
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
  title: 'History and forecast of the municipality',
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

export const FORECAST = {
  /**
   * Writes the wide range.
   * @param {YieldForecast} forecast Forecast of a year.
   * @return {string} Both limits.
   */
  range({year, low_t_ha: low, high_t_ha: high}) {
    return `${year}: between ${formatNumber(low, 2)} and ${tons(high)}`;
  },
  headers: ['Year', 'Limits', 'Center', 'Right', 'Worst year'],
  /**
   * Builds the row of a year.
   * @param {YieldForecast} forecast Forecast of the year.
   * @param {ForecastYear} test Test of its limits.
   * @return {string[]} Cells.
   */
  row(forecast, test) {
    return [
      String(forecast.year),
      formatRange(forecast.low_t_ha, forecast.high_t_ha),
      formatNumber(forecast.yield_t_ha, 2),
      `${formatNumber(test.coverage_pct)}%`,
      `${formatNumber(test.worst_coverage_pct)}%`,
    ];
  },
  /**
   * Writes the central value and the narrow range.
   * @param {YieldForecast} forecast Forecast.
   * @param {Place} municipality Municipality.
   * @return {string} A paragraph.
   */
  center(forecast, municipality) {
    const low = formatNumber(forecast.inner_low_t_ha, 2);
    return (
      `This is the forecast for the average of ` +
      `${titleCase(municipality.name)}. The central value is ` +
      `${tons(forecast.yield_t_ha)}, and the inner band goes from ${low} to ` +
      `${tons(forecast.inner_high_t_ha)}.`
    );
  },
  reliability: 'How often is it right? ',
  /**
   * Tells how often the ranges were right.
   * @param {ForecastValidation} validation Test of the forecast.
   * @return {string} A paragraph.
   */
  coverage({years}) {
    const list = years.map((test) => {
      const share = formatNumber(test.coverage_pct);
      return (
        `${test.year}, ${share}% (${test.tested_years} past years ` +
        `tested; the worst, ${test.worst_year})`
      );
    });
    return (
      'When forecasting past years only with what was known at the time, the ' +
      `actual figure was between both limits this often: ${list.join('; ')}.`
    );
  },
  yearsAhead:
    'The percentage stays similar because, on average, the limits open with ' +
    'each year, not because more is known. We do not show more years because they did not ' +
    'pass our test with past data.',
  /**
   * Compares the central value with repeating the previous year.
   * @param {ForecastValidation} validation Test of the forecast.
   * @return {string} A sentence.
   */
  againstPreviousYear({ci_low: low}) {
    return low > 0
      ? 'The central value is more accurate than repeating the previous year.'
      : 'It is not proven that the central value is more accurate than ' +
          'repeating the previous year: look at the limits, not at a single ' +
          'number.';
  },
  method:
    'The limits come from a machine learning model (LightGBM), trained with ' +
    'the history of every municipality and corrected with its errors in ' +
    'earlier years. It does not predict the harvest of your plot, ' +
    'and a new planting takes years to produce.',
  copied:
    'The last figure repeats the one of the year before. Limits that are very ' +
    'close may come from the copied data, not from more certainty.',
  /**
   * Tells that the municipality has no forecast.
   * @param {number} year Predicted year.
   * @return {string} A sentence.
   */
  missing(year) {
    return (
      `There is no forecast for ${year}, because the municipality has no ` +
      `valid figure in ${year - 1}.`
    );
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
  forecastBands: ['Limits of the forecast', 'Inner band'],
  forecastFlag: 'Forecast',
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
  chartTitle: 'Yields and forecast of the sites, t/ha',
  chartNote:
    'Each line is the average of the municipality. The colored area goes ' +
    'between the limits of the forecast, and the dashed line is its central ' +
    'value. Where two areas overlap, nobody knows which one will yield more.',
  year: 'Year',
  /**
   * Names the forecast of a year.
   * @param {number} year Predicted year.
   * @return {string} The label.
   */
  forecast(year) {
    return `Forecast ${year}`;
  },
  /**
   * Writes the limits of a forecast and how often they were right.
   * @param {YieldForecast} forecast Forecast of a year.
   * @param {ForecastYear|undefined} test Test of its limits.
   * @return {string} Limits and percentage.
   */
  forecastValue({low_t_ha: low, high_t_ha: high}, test) {
    if (!test) return `${formatRange(low, high)} t/ha`;
    const share = formatNumber(test.coverage_pct);
    return `${formatRange(low, high)} t/ha (right ${share}% of the time)`;
  },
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
  notSupported: 'no class',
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
    return `, downloaded on ${formatDate(date, LOCALE)}`;
  },
};

/**
 * @fileoverview Write every text of the page in English. The other languages
 * have the same exports.
 */

import {UNITS_PER_TON} from '../services/profitability.js';
import {
  createMinimumFormatter,
  createMoneyFormatter,
  formatDate,
  createNumberFormatter,
  formatPlaceName,
  convertToTitleCase,
} from './format.js';

/**
 * @import {
 *   Accuracy, ComparisonTest, Contribution, Crop, Currency, ElevationRange,
 *   ForecastValidation, Metadata, NearbyMunicipality, Period, PeriodZone,
 *   Place, Point, PriceUnit, ProfitField, ProfitOutcome, Quality,
 *   SuitabilityClass, Warming, YieldClass, YieldForecast,
 * } from '../types.js'
 */

const LOCALE = 'en-US';
/** Name the score of choosing at random between two, in %. */
const CHANCE_PCT = 50;

/**
 * List the texts of `index.html` by the value of their `data-text` attribute.
 * @type {Record<string, string>}
 */
export const STATIC_TEXT = {
  pageTitle: 'Coffee and cocoa in Colombia: how does your area yield?',
  skipToResult: 'Skip to the result',
  brand: 'Coffee and cocoa',
  change: 'Change',
  heading: 'How does your area yield?',
  cropLegend: 'Crop',
  coffeeOption: 'Coffee',
  cocoaOption: 'Cocoa',
  search: 'Find your municipality',
  orChoose: 'or choose',
  departmentLabel: 'Department',
  municipalityLabel: 'Municipality',
  exploreTab: 'Explore',
  compareTab: 'Compare',
  guideTab: 'How to read',
  guideTitle: 'How to read the results',
};

/** Write a number, with the decimals that are asked for. */
export const formatNumber = createNumberFormatter(LOCALE);

/** Write the harvest in kilos in multiples of this number. */
const KILO_ROUNDING = 10;

/**
 * Write this before the amounts of each currency.
 * @type {Record<Currency, string>}
 */
export const CURRENCY_SYMBOL = {pesos: 'COP\u00a0', dollars: 'US$'};

/** @type {import('./format.js').MoneyStyle} */
const MONEY = {
  formatNumber,
  symbols: CURRENCY_SYMBOL,
  millions: 'million',
};

/** Write an amount of money in few digits, without its sign. */
export const formatMoney = createMoneyFormatter(MONEY);

/** Write the lowest price that covers some expenses. */
export const formatMinimum = createMinimumFormatter(MONEY);

/**
 * Write a harvest in the unit of the price.
 * @param {number} tons Harvest.
 * @param {PriceUnit} unit Unit.
 * @return {string} The number, without its unit.
 */
function formatHarvest(tons, unit) {
  if (unit === 'ton') return formatNumber(tons, 2);
  const tens = Math.round((tons * UNITS_PER_TON[unit]) / KILO_ROUNDING);
  return formatNumber(tens * KILO_ROUNDING);
}

/**
 * Write a percentage without decimals.
 * @param {number} value Percentage.
 * @return {string} Text such as "80%".
 */
export function formatPercent(value) {
  return `${formatNumber(value)}%`;
}

/**
 * Write a yield with its unit.
 * @param {number} value Yield.
 * @return {string} Text such as "1.05 t/ha".
 */
function formatTons(value) {
  return `${formatNumber(value, 2)} t/ha`;
}

/**
 * Write two yields without their unit.
 * @param {number} low Lower one.
 * @param {number} high Higher one.
 * @return {string} The range.
 */
export function formatRange(low, high) {
  return `${formatNumber(low, 2)} – ${formatNumber(high, 2)}`;
}

/**
 * Write a value with its interval.
 * @param {number} value Value.
 * @param {number} low Lower end.
 * @param {number} high Upper end.
 * @return {string} The value and, in brackets, the interval.
 */
function formatInterval(value, low, high) {
  const [middle, start, end] = [value, low, high].map((v) =>
    formatNumber(v, 2),
  );
  return `${middle} (95% interval: ${start} to ${end})`;
}

/** @type {string} */
export const NO_DATA = 'no data';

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
  good: 'Good',
  fair: 'Fair',
  low: 'Weak',
  insufficient: 'Too few',
};

/** @type {Record<Quality, string>} */
const QUALITY_DETAIL = {
  good:
    'Good: less than a quarter of the years are copied, adjusted or ' +
    'discarded.',
  fair:
    'Fair: between a quarter and half of the years are copied, adjusted or ' +
    'discarded.',
  low: 'Weak: half of the years or more are copied, adjusted or discarded.',
  insufficient: 'Too few: there are fewer than five years of data.',
};

/**
 * Explain the flags that keep a value; the empty one is the usual case.
 * @type {Record<string, string>}
 */
export const RECORD_FLAG = {
  '': 'Own figure for the year',
  'copied': 'Repeats the previous year',
  'adjusted': 'General adjustment, the same in most of the country',
};

/**
 * Explain the reasons to discard a record.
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

const OUTSIDE_COLOMBIA =
  'That point is outside Colombia. Enter latitude and longitude, for ' +
  'example 1.85, -76.05.';
const UNAVAILABLE = 'The data could not be loaded. Try again in a moment.';

/**
 * Explain an error of the API.
 * @param {string} code Code of the error.
 * @param {Point|null} suggestion Point the person may have meant.
 * @return {string} The message.
 */
export function explainApiError(code, suggestion) {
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

export const SHEET = {
  close: 'Close',
};

export const PICKER = {
  search: 'Find your municipality',
  another: 'Find another municipality',
  departments: 'Departments',
  choose: 'Choose',
  none: 'No results',
  /**
   * Tell that the municipality has no records of a crop.
   * @param {Crop} crop Crop.
   * @param {Place} municipality Municipality.
   * @return {string} A sentence.
   */
  missing(crop, municipality) {
    const name = convertToTitleCase(municipality.name);
    return `There are no ${CROP[crop]} records in ${name}.`;
  },
};

export const MAP = {
  /**
   * Describe the map.
   * @param {Place|null} municipality Marked municipality, if there is one.
   * @return {string} The description.
   */
  label(municipality) {
    return municipality
      ? `Map of Colombia with ${formatPlaceName(municipality)}`
      : 'Map of Colombia';
  },
};

export const PLOT = {
  title: 'Your plot (optional)',
  seat: 'Town center (DANE)',
  /**
   * Tell that the point of the person is in use.
   * @param {Point} point Coordinates.
   * @return {string} The label.
   */
  ownPoint({lat, lon}) {
    return `Your point (${lat}, ${lon})`;
  },
  intro:
    'By default we use the town center (coordinates from DANE) and its ' +
    'elevation (SRTM). Your point refines the area level and the ' +
    'elevation. The history and the forecast are still those of the ' +
    'municipality.',
  coordinates: 'Latitude, longitude',
  elevation: 'Elevation (m)',
  save: 'Use this point',
  reset: 'Back to the town center',
  invalidCoordinates: 'Enter latitude and longitude, for example 1.85, -76.05.',
  /**
   * Explain the valid elevations.
   * @param {number} max Highest elevation.
   * @return {string} The message.
   */
  invalidElevation(max) {
    return `The elevation goes from 0 to ${formatNumber(max)} meters.`;
  },
  /**
   * Tell that the point is nearer to another municipality.
   * @param {Place} municipality The other one.
   * @return {string} A sentence.
   */
  nearer(municipality) {
    return `That point is closer to ${formatPlaceName(municipality)}.`;
  },
  /**
   * Offer to change to the other municipality.
   * @param {Place} municipality The other one.
   * @return {string} The label of the button.
   */
  changeTo(municipality) {
    return `Change to ${convertToTitleCase(municipality.name)}`;
  },
  /**
   * Offer to keep the municipality.
   * @param {Place} municipality Chosen municipality.
   * @return {string} The label of the button.
   */
  stayIn(municipality) {
    return `Stay in ${convertToTitleCase(municipality.name)}`;
  },
};

export const LEVEL = {
  title: 'Area level',
  /** @type {Record<YieldClass, string>} */
  name: {
    low: 'Low yield',
    medium: 'Medium yield',
    high: 'High yield',
  },
  against: 'against other areas of Colombia',
  none: 'No area level',
  tooFar: 'There are no data nearby',
  /**
   * Tell in a few words why a crop has no levels.
   * @param {Crop} crop Crop.
   * @return {string} The reason.
   */
  notReliable(crop) {
    return `Not reliable for ${CROP[crop]}`;
  },
  /**
   * Describe the yields around a site.
   * @param {number} count Number of neighbors.
   * @param {Crop} crop Crop.
   * @param {PeriodZone} zone Yields of the neighbors.
   * @return {string} A paragraph.
   */
  usualRange(count, crop, zone) {
    const low = formatNumber(zone.low_t_ha, 2);
    return (
      `In the ${count} nearest municipalities with ${CROP[crop]}, yields ` +
      `have usually been between ${low} and ${formatTons(zone.high_t_ha)}. The ` +
      `national average is ${formatTons(zone.national_t_ha)}.`
    );
  },
  periodHeaders: ['In t/ha', 'Zone', 'Mean', 'Range', 'Country'],
  /**
   * Build the row of a period.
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
   * Warn about a change of class.
   * @param {YieldClass} before Class in the old period.
   * @param {YieldClass} after Class in the new period.
   * @param {Record<Period, string>} labels Years of each period.
   * @param {number} changeYear Year in which the reporting system changed.
   * @return {string} A paragraph.
   */
  classChanged(before, after, labels, changeYear) {
    return (
      `The level of the area changed: it was ${YIELD_CLASS[before]} in ` +
      `${labels.old} and is ${YIELD_CLASS[after]} in ${labels.new}. The way ` +
      `of reporting the data also changed in ${changeYear}, so the change ` +
      'may not be real.'
    );
  },
  moderate:
    'The level ranks areas with moderate accuracy. The tons describe what ' +
    'the neighboring municipalities reported; they do not predict your ' +
    'harvest.',
  /**
   * Explain why a remote site has no level.
   * @param {Crop} crop Crop.
   * @param {NearbyMunicipality} nearest Nearest municipality with the crop.
   * @param {number} maxKm Farthest distance that is classified.
   * @return {string} A paragraph.
   */
  tooFarDetail(crop, nearest, maxKm) {
    const distance = formatNumber(nearest.distance_km);
    return (
      `The nearest municipality with ${CROP[crop]} is ${formatPlaceName(nearest)}, ` +
      `${distance} km away. Beyond ${maxKm} km we do not classify the zone, ` +
      'because nothing that was observed represents it.'
    );
  },
  /**
   * Explain why a crop has no levels.
   * @param {Crop} crop Crop.
   * @return {string} A paragraph.
   */
  notSupportedDetail(crop) {
    return (
      'When tested on later years, the neighboring municipalities could not ' +
      `tell where ${CROP[crop]} yields more. That is why we show no level.`
    );
  },
};

export const FORECAST = {
  years: 'Year of the forecast',
  /**
   * Title a predicted year.
   * @param {number} year Year.
   * @return {string} The title.
   */
  predicted(year) {
    return `Forecast ${year}`;
  },
  /**
   * Title a year with data.
   * @param {number} year Year.
   * @return {string} The title.
   */
  reported(year) {
    return `Reported in ${year}`;
  },
  /**
   * Write the central value.
   * @param {number} value Yield.
   * @return {string} The value with its name.
   */
  center(value) {
    return `Center: ${formatNumber(value, 2)}`;
  },
  /**
   * Tell how often the limits were right.
   * @param {number} times Times out of ten, rounded.
   * @param {number} percentage Exact percentage.
   * @return {string} The accuracy.
   */
  right(times, percentage) {
    const exact = formatPercent(percentage);
    return `Right ${times} times in 10 (${exact})`;
  },
  /**
   * Tell how often the limits were right, in fewer words.
   * @param {number} percentage Percentage.
   * @return {string} The accuracy.
   */
  accuracy(percentage) {
    return `Accuracy: ${formatPercent(percentage)}`;
  },
  /**
   * Tell how often they were right in the worst year.
   * @param {number} percentage Percentage.
   * @return {string} The accuracy of that year.
   */
  worst(percentage) {
    return `Worst year: ${formatPercent(percentage)}`;
  },
  /**
   * Describe the chart.
   * @param {Crop} crop Crop.
   * @param {Place} municipality Municipality.
   * @return {string} The description.
   */
  chart(crop, municipality) {
    const name = formatPlaceName(municipality);
    return (
      `History and forecast of the ${CROP[crop]} yield in ${name}. ` +
      'The data are in “See table”.'
    );
  },
  average:
    'Average of the municipality, not of your plot or of a new planting.',
  showTable: 'See table',
  copied:
    'The last figure repeats the one of the year before. Limits that are ' +
    'very ' +
    'close may come from the copied data, not from more certainty.',
  /**
   * Tell that the municipality has no forecast.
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

export const PROFIT = {
  open: 'Calculate the profit',
  question: 'How much could you earn?',
  /**
   * Title the panel.
   * @param {Crop} crop Crop.
   * @param {Place} municipality Municipality.
   * @param {number} year Predicted year.
   * @return {string} The title.
   */
  title(crop, municipality, year) {
    const name = convertToTitleCase(municipality.name);
    return `${convertToTitleCase(CROP[crop])} in ${name}, ${year}`;
  },
  /**
   * Tell the result in few words, under the button.
   * @param {number} year Predicted year.
   * @param {string} amount Money.
   * @param {boolean} isLoss Whether the money is lost.
   * @return {string} The result.
   */
  headline(year, amount, isLoss) {
    return `${year}: a ${isLoss ? 'loss' : 'profit'} of about ${amount}`;
  },
  gain: 'You would earn about',
  loss: 'You would lose about',
  /**
   * Compare the profit with the expenses.
   * @param {number} percentage Percentage of the expenses.
   * @param {boolean} isLoss Whether it is a loss.
   * @return {string} A sentence.
   */
  share(percentage, isLoss) {
    const share = formatPercent(percentage);
    return isLoss
      ? `You lose ${share} of what you spend`
      : `${share} on top of what you spend`;
  },
  low: 'Low harvest',
  high: 'High harvest',
  /**
   * Tell the profit of a case.
   * @param {string} amount Money.
   * @param {boolean} isLoss Whether it is lost.
   * @return {string} The result.
   */
  result(amount, isLoss) {
    return `You ${isLoss ? 'lose' : 'earn'} ${amount}`;
  },
  /**
   * Explain in which harvests the expenses are recovered.
   * @param {ProfitOutcome} outcome The outcome.
   * @param {string} low Money of the low harvest.
   * @param {string} high Money of the high harvest.
   * @return {string} A sentence.
   */
  outcome(outcome, low, high) {
    return {
      always: `Even with the low harvest you would earn ${low}, at that price.`,
      usually: `If the harvest is low, you would lose ${low}.`,
      only_high:
        'The central harvest does not cover the expenses; with the high one ' +
        `you would earn ${high}.`,
      never: 'Not even the high harvest covers the expenses, at that price.',
    }[outcome];
  },
  currency: 'Currency',
  /** @type {Record<Currency, string>} */
  currencies: {pesos: 'Pesos', dollars: 'Dollars'},
  hectares: 'Hectares in production',
  hectaresHint: 'Only the ones that already give a harvest.',
  /**
   * Tell the harvest of those hectares.
   * @param {number} low Tons, with the lower limit.
   * @param {number} high Tons, with the upper limit.
   * @param {PriceUnit} unit Unit to use.
   * @return {string} A sentence.
   */
  harvest(low, high, unit) {
    const [from, to] = [low, high].map((tons) => formatHarvest(tons, unit));
    const name = unit === 'ton' ? 'tons' : 'kilos';
    return `Estimated harvest: ${from} to ${to} ${name}`;
  },
  expenses: 'Expenses of the year, in total',
  expensesHint: 'What you spend in a year on those hectares.',
  /**
   * Tell the expenses of each hectare.
   * @param {string} amount Money.
   * @return {string} A sentence.
   */
  perHectare(amount) {
    return `That is ${amount} per hectare`;
  },
  price: 'Selling price',
  priceUnit: 'Unit of the price',
  /** @type {Record<PriceUnit, string>} */
  units: {ton: 'Per ton', kilo: 'Per kilo'},
  /** @type {Record<PriceUnit, string>} */
  per: {ton: 'per ton', kilo: 'per kilo'},
  /** @type {Record<Crop, string>} */
  product: {
    coffee: 'Of dry parchment coffee, the way it is sold.',
    cocoa: 'Of dry cocoa beans.',
  },
  /**
   * Ask for the figures that are missing.
   * @param {ProfitField[]} fields Missing ones, at least one.
   * @return {string} A sentence.
   */
  missing(fields) {
    const names = {
      hectares: 'the hectares',
      expenses: 'your expenses',
      price: 'the price',
    };
    const list = new Intl.ListFormat(LOCALE).format(
      fields.map((field) => names[field]),
    );
    return `Enter ${list} to see the result here.`;
  },
  minimum: 'Lowest price without a loss',
  /**
   * Compare the price with the lowest one.
   * @param {number} percentage How far the price is, in % of it. It is negative
   *     when the price is lower.
   * @return {string} A sentence.
   */
  margin(percentage) {
    return percentage < 0
      ? `Your price would have to rise by ${formatPercent(Math.ceil(-percentage))}.`
      : `Your price could fall by ${formatPercent(Math.floor(percentage))} ` +
          'before a loss.';
  },
  /**
   * Tell the lowest price of the low harvest.
   * @param {string} amount Money.
   * @return {string} A sentence.
   */
  lowMinimum(amount) {
    return `If the harvest is low: ${amount}`;
  },
  /**
   * Tell how often the harvest was between the low one and the high one.
   * @param {number} times Times out of ten, rounded.
   * @param {number} percentage Exact percentage.
   * @return {string} A sentence.
   */
  right(times, percentage) {
    return (
      `The harvest fell between the low and the high one ${times} times in 10 ` +
      `(${formatPercent(percentage)})`
    );
  },
  /**
   * Tell the worst year, and that the price is not predicted.
   * @param {number} percentage Percentage of the worst year.
   * @return {string} Two sentences.
   */
  worst(percentage) {
    return (
      `Worst year: ${formatPercent(percentage)}. The price can change too, ` +
      'and the application does not predict it.'
    );
  },
  /**
   * Offer the result in the other currency.
   * @param {Currency} currency The other currency.
   * @return {string} The label.
   */
  seeIn(currency) {
    return `See it in ${currency} too`;
  },
  exchangeRate: 'Pesos per dollar',
  exchangeRateHint: 'Enter the exchange rate that you want to use.',
  /**
   * Tell the result in the other currency.
   * @param {string} amount Money.
   * @param {boolean} isLoss Whether it is lost.
   * @return {string} A sentence.
   */
  converted(amount, isLoss) {
    return `You would ${isLoss ? 'lose' : 'earn'} about ${amount}.`;
  },
  whichExpenses: 'Which expenses to include',
  whichExpensesDetail:
    'Fertilizer, pest control, labor, picking, washing or fermentation, ' +
    'drying and transport. Leave out what the planting cost.',
  method: 'How it is calculated',
  /**
   * Explain the operations.
   * @param {Crop} crop Crop.
   * @param {number} green Kilos of green coffee.
   * @param {number} parchment Kilos of parchment that give them.
   * @return {string} A paragraph.
   */
  methodDetail(crop, green, parchment) {
    const unit =
      crop === 'coffee'
        ? `The yield is in green coffee: ${green} kg of it come from about ` +
          `${parchment} kg of dry parchment, and it is converted so.`
        : 'The yield is in dry beans.';
    return (
      `Harvest times price, minus the expenses. ${unit} The expenses stay ` +
      'the same in the three cases, although picking less also costs less.'
    );
  },
  limits:
    'It uses the average of the municipality, not of your plot. It is an ' +
    'estimate to guide you, not investment advice. Your figures never leave ' +
    'this device.',
};

export const TABLE = {
  title: 'History and forecast',
  headers: ['Year', 't/ha', 'Hectares', 'Figure'],
  /**
   * Describe a predicted year.
   * @param {YieldForecast} forecast Forecast of the year.
   * @return {string} Central value and inner band.
   */
  forecast({yield_t_ha: center, inner_low_t_ha: low, inner_high_t_ha: high}) {
    const middle = formatNumber(center, 2);
    const band = formatRange(low, high);
    return `Forecast. Center: ${middle}; inner band: ${band}`;
  },
};

export const RELIABILITY = {
  title: 'How often is it right?',
  intro:
    'We forecast past years without seeing the real figure. It fell inside ' +
    'the range this often:',
  /**
   * Name the figure of all the years.
   * @param {number} count Past years of the test.
   * @return {string} The label.
   */
  all(count) {
    return `${count} tested years`;
  },
  /**
   * Name the figure of the worst year.
   * @param {number} year The year.
   * @return {string} The label.
   */
  worst(year) {
    return `The worst, ${year}`;
  },
  /**
   * Compare the central value with repeating the previous year.
   * @param {ForecastValidation} validation Test of the forecast.
   * @return {string} A sentence.
   */
  center({ci_low: low}) {
    return low > 0
      ? 'The central value is more accurate than repeating the previous year.'
      : 'It is not proven that the central value is more accurate than ' +
          'repeating the previous year: look at the limits, not at a single ' +
          'number.';
  },
  yearsAhead:
    'The percentage stays similar because, on average, the limits open with ' +
    'each year, not because more is known. We do not show more years ' +
    'because they did not pass our test with past data.',
};

export const SUITABILITY_SHEET = {
  title: 'Suitability',
  highOrMedium: 'high or medium',
  intro:
    'Share of the municipality in each class, from UPRA. Your plot may be ' +
    'in any of them.',
  missing: 'UPRA does not publish the suitability of this municipality.',
  link: 'Check the exact point on the UPRA map',
};

export const RAINFALL = {
  title: 'Rainfall',
  yearly: 'a year',
  source: 'Mean rainfall of each month, in millimeters (CHIRPS).',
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
   * Write an amount of rainfall.
   * @param {number} total Millimeters.
   * @return {string} The amount with its unit.
   */
  amount(total) {
    return `${formatNumber(total)} mm`;
  },
};

export const ELEVATION = {
  title: 'Elevation',
  aboveSea: 'above sea level',
  /**
   * Write an elevation.
   * @param {number} meters Elevation.
   * @return {string} The elevation with its unit.
   */
  meters(meters) {
    return `${formatNumber(meters)} m`;
  },
  ofSeat: 'It is that of the town center, not of your plot (SRTM).',
  ofPlot: 'It is the one you entered for your plot.',
  noSeat: 'We do not know the elevation of the town center.',
  noPlot: 'Enter the elevation of your plot to compare it with the area.',
  /**
   * Describe the elevation of the neighbors.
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
   * Compare the plot with the neighbors.
   * @param {number} elevation Elevation of the plot.
   * @param {ElevationRange} range Lowest and highest elevation.
   * @return {string} One or two sentences.
   */
  comparison(elevation, {min_m: min, max_m: max}) {
    const plot = `Your plot, at ${formatNumber(elevation)} m, is`;
    const worse = 'The data of the zone represent it less well.';
    if (elevation < min) return `${plot} below all of them. ${worse}`;
    if (elevation > max) return `${plot} above all of them. ${worse}`;
    return `${plot} within that range.`;
  },
  /**
   * Describe the observed warming.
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

export const DATA = {
  title: 'Data',
  ownYears: 'own years',
  /**
   * Explain the quality label.
   * @param {Quality} quality Label.
   * @return {string} A sentence.
   */
  quality(quality) {
    return QUALITY_DETAIL[quality];
  },
  flags:
    'An own year is neither copied, adjusted nor discarded. In the chart, ' +
    'the copied and the adjusted ones are hollow circles.',
  /**
   * Explain the vertical line of the chart.
   * @param {number} year Year in which the reporting system changed.
   * @return {string} A sentence.
   */
  seriesBreak(year) {
    return (
      `The vertical line marks the change of reporting system in ${year}: ` +
      'the two parts are not fully comparable.'
    );
  },
};

export const BEFORE = {
  title: 'Before planting',
  visit: 'Technical visit',
  soil: 'Soil analysis',
  legal: 'Legal land use',
};

export const COMPARISON = {
  start: 'Compare with another municipality',
  see: 'See the comparison',
  /**
   * Title the comparison of a crop.
   * @param {Crop} crop Crop.
   * @return {string} The title.
   */
  title(crop) {
    return `Compare ${CROP[crop]}`;
  },
  /**
   * Title the list to add a municipality.
   * @param {Crop} crop Crop.
   * @return {string} The title.
   */
  addCrop(crop) {
    return `Add ${CROP[crop]}`;
  },
  add: 'Add a municipality',
  /**
   * Invite to add municipalities.
   * @param {number} limit Highest number of municipalities.
   * @return {string} A sentence.
   */
  empty(limit) {
    return `Add up to ${limit} municipalities.`;
  },
  /**
   * Tell that there is no room for another municipality.
   * @param {number} limit Highest number of municipalities.
   * @return {string} Two sentences.
   */
  full(limit) {
    return (
      `There are already ${limit}, the maximum. ` + 'Remove one to add another.'
    );
  },
  /**
   * Describe the chart.
   * @param {Crop} crop Crop.
   * @return {string} The description.
   */
  chart(crop) {
    return (
      `History and forecast of the ${CROP[crop]} yield in the chosen ` +
      'municipalities. ' +
      'The data are in “See table”.'
    );
  },
  /**
   * Tell which of two municipalities would yield more.
   * @param {string} first The one with the higher central value.
   * @param {string} second The next one.
   * @param {number} times Times out of ten.
   * @return {string} A sentence.
   */
  favorite(first, second, times) {
    return `${first} would yield more than ${second} in ${times} out of 10 cases.`;
  },
  /**
   * Tell that the test does not separate two municipalities.
   * @param {string} first The one with the higher central value.
   * @param {string} second The next one.
   * @return {string} A sentence.
   */
  tied(first, second) {
    return `There is no clear favorite between ${first} and ${second}.`;
  },
  /**
   * Name the municipality with less risk.
   * @param {string} name Name of the municipality.
   * @param {number} low Its lower limit.
   * @return {string} One or two sentences.
   */
  safest(name, low) {
    return (
      `Less risk: ${name}. It has the highest lower limit ` +
      `(${formatTons(low)}).`
    );
  },
  /**
   * Name the municipality with more potential.
   * @param {string} name Name of the municipality.
   * @param {number} high Its upper limit.
   * @return {string} One or two sentences.
   */
  highest(name, high) {
    return (
      `More potential: ${name}. It has the highest upper limit ` +
      `(${formatTons(high)}).`
    );
  },
  /**
   * Name the municipality with less risk and more potential.
   * @param {string} name Name of the municipality.
   * @return {string} A sentence.
   */
  bestLimits(name) {
    return (
      `Less risk and more potential: ${name}, with both limits higher ` +
      'than the rest.'
    );
  },
  why: 'Where does this come from?',
  /**
   * Name the button that takes a municipality out.
   * @param {string} name Name of the municipality.
   * @return {string} The label.
   */
  remove(name) {
    return `Remove ${name}`;
  },
};

/**
 * Write a percentage with one decimal.
 * @param {number} value Percentage.
 * @return {string} Text such as "66.1%".
 */
function formatExactPercent(value) {
  return `${formatNumber(value, 1)}%`;
}

/** Explain the test of the comparison in past years. */
export const ODDS = {
  title: 'Which would yield more?',
  /**
   * Describe the test.
   * @param {number} years Past years of the test.
   * @return {string} A paragraph.
   */
  intro(years) {
    return (
      `We took ${years} past years and compared the municipalities in pairs, ` +
      'only with what was known before each year and without copied or ' +
      'adjusted figures. This is how often the one ' +
      'that the forecast put first yielded more, by the difference between ' +
      'their central values:'
    );
  },
  headers: ['Difference', 'Yielded more', 'Tie'],
  /**
   * Name a group of pairs by the difference between their central values.
   * @param {number} low Lower end, in %.
   * @param {number|null} high Upper end, or null in the last group.
   * @return {string} The label.
   */
  gap(low, high) {
    if (high === null) return `${low}% or more`;
    return `${low} to ${high}%`;
  },
  /**
   * Compare the forecast with choosing by the last yield.
   * @param {ComparisonTest} test Test of the year.
   * @return {string} A paragraph.
   */
  simpleRule({score, last_yield_score: last}) {
    return (
      `In total it was right ${formatExactPercent(score)} of the time, counting ` +
      `each tie as half; guessing would give ${formatPercent(CHANCE_PCT)}. Choosing ` +
      'the one with the higher last yield was right ' +
      `${formatExactPercent(last)} of the time.`
    );
  },
  notSupported:
    'These results are not enough to tell which will yield more, so we only ' +
    'show the limits of each one.',
  floor:
    'Risk: in those years, the one with the higher lower limit fell below ' +
    'that value less often than the other.',
  ceiling:
    'Potential: the one with the higher upper limit rose above the upper ' +
    'limit of the other more often than the other way round.',
};

export const GUIDE = {
  level: {
    title: 'Level',
    text: 'The more bars, the better the area yields against the country.',
  },
  range: {
    title: 'Range',
    text:
      'What is possible, from the low limit to the high one. Wider is less ' +
      'certain.',
  },
  accuracy: {
    title: 'Accuracy',
    text: 'Out of 10 forecasts of past years, how many fell in the range.',
  },
  advice:
    'The data are averages of the municipality: they do not say what will ' +
    'happen in your plot or recommend investing.',
};

export const METHOD = {
  title: 'Method and tests',
  forecast:
    'The limits come from a machine learning model (LightGBM), trained with ' +
    'the history of every municipality and corrected with its errors in ' +
    'earlier years. It does not predict the harvest of your plot, ' +
    'and a new planting takes years to produce.',
  shown: 'We show the area level.',
  notShown: 'We do not show an area level.',
  /**
   * Tell how often the ranges were right.
   * @param {ForecastValidation} validation Test of the forecast.
   * @return {string} A paragraph.
   */
  coverage({years}) {
    const list = years.map((test) => {
      const share = formatPercent(test.coverage_pct);
      return (
        `${test.year}, ${share} (${test.tested_years} past years ` +
        `tested; the worst, ${test.worst_year})`
      );
    });
    return (
      'When forecasting past years only with what was known at the time, the ' +
      `actual figure was between both limits this often: ${list.join('; ')}.`
    );
  },
  /**
   * Describe how well the method ranks zones.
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
      `${formatInterval(accuracy.spearman, low, high)}; 1 would be perfect and 0, ` +
      'chance.'
    );
  },
  /**
   * Describe the zones marked as high and as low.
   * @param {Accuracy} accuracy Accuracy in unseen municipalities.
   * @return {string} A paragraph.
   */
  terciles(accuracy) {
    const correct = formatPercent(accuracy.pct_high_correct);
    const high = formatNumber(accuracy.high_tercile, 2);
    const low = formatNumber(accuracy.low_tercile, 2);
    return (
      `Of the municipalities marked as high, ${correct} really were; by ` +
      `chance it would be 33%. On average they yielded ${high} times the ` +
      `national mean, against ${low} for those marked as low.`
    );
  },
  /**
   * Describe what climate adds to the model.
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
  title: 'Sources',
  /**
   * Name a source.
   * @param {string} id Identifier.
   * @return {string} The name, or the identifier when it is unknown.
   */
  name(id) {
    return SOURCE[id] ?? id;
  },
  /**
   * Tell when a source was downloaded.
   * @param {string} date Date as YYYY-MM-DD.
   * @return {string} End of the sentence that starts with the name.
   */
  downloadedOn(date) {
    return `, downloaded on ${formatDate(date, LOCALE)}`;
  },
};

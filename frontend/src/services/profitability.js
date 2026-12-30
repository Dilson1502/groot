/**
 * @fileoverview Estimate what a harvest would leave with the prices and the
 * expenses of the person. The figures stay in the browser. No DOM access.
 */

import {computePercentage} from './summaries.js';

/**
 * @import {
 *   Crop, HarvestCases, PriceUnit, Profit, ProfitDraft, ProfitDrafts,
 *   ProfitOutcome, YieldForecast,
 * } from '../types.js'
 */

/**
 * Measure the dry parchment coffee that gives `GREEN_KG` of green coffee. The
 * National Federation of Coffee Growers sets its reference price with this
 * factor. The yields are in green coffee, but the growers sell parchment.
 */
export const PARCHMENT_KG = 94;
export const GREEN_KG = 70;

/**
 * Turn a ton of the reported yield into tons of what the growers sell. The
 * yield of cocoa is already reported in dry beans.
 * @type {Record<Crop, number>}
 */
const SOLD_PER_TON = {coffee: PARCHMENT_KG / GREEN_KG, cocoa: 1};

/** Divide each peso or dollar into this many cents. */
const CENTS = 100;

/**
 * Say how many of each unit of the price there are in a ton.
 * @type {Record<PriceUnit, number>}
 */
export const UNITS_PER_TON = {ton: 1, kilo: 1000};

/**
 * Create the figures of a crop before the person types any.
 * @return {ProfitDraft} One hectare, without expenses or price.
 */
function createDraft() {
  return {
    hectares: 1,
    unit: 'ton',
    pesos: {expenses: 0, pricePerTon: 0},
    dollars: {expenses: 0, pricePerTon: 0},
  };
}

/**
 * Create the figures of both crops, which are kept apart.
 * @return {ProfitDrafts} The figures.
 */
export function createDrafts() {
  return {
    currency: 'pesos',
    pesosPerDollar: 0,
    crops: {coffee: createDraft(), cocoa: createDraft()},
  };
}

/**
 * Round money to cents, to drop the noise of the operations.
 * @param {number} value Money.
 * @return {number} Rounded money.
 */
function roundToCents(value) {
  return Math.round(value * CENTS) / CENTS;
}

/**
 * Apply the same operation to the three cases of a harvest.
 * @param {HarvestCases} cases Values.
 * @param {(value: number) => number} operate Turns a value into another.
 * @return {HarvestCases} New values.
 */
function changeCases({low, center, high}, operate) {
  return {low: operate(low), center: operate(center), high: operate(high)};
}

/**
 * Estimate the tons that would be sold.
 * @param {Crop} crop Crop.
 * @param {YieldForecast} forecast Forecast of the year.
 * @param {number} hectares Hectares in production.
 * @return {HarvestCases} Tons of dry parchment coffee or of dry cocoa beans.
 */
export function estimateHarvest(crop, forecast, hectares) {
  const {low_t_ha: low, yield_t_ha: center, high_t_ha: high} = forecast;
  return changeCases(
    {low, center, high},
    (tons) => tons * hectares * SOLD_PER_TON[crop],
  );
}

/**
 * Estimate the profit of a harvest. The expenses are the same in every case.
 * @param {HarvestCases} harvest Tons that would be sold.
 * @param {number} expenses Expenses of the year.
 * @param {number} pricePerTon Selling price.
 * @return {Profit|null} The result, in the currency of the figures, or null
 *     when any of them is missing.
 */
export function computeProfit(harvest, expenses, pricePerTon) {
  if (!(harvest.center > 0 && expenses > 0 && pricePerTon > 0)) return null;
  const profit = changeCases(harvest, (tons) =>
    roundToCents(tons * pricePerTon - expenses),
  );
  const minimum = expenses / harvest.center;
  return {
    ...profit,
    returnPct: computePercentage(profit.center, expenses),
    minimumPerTon: minimum,
    // Leave out a price that no harvest could reach.
    lowMinimumPerTon: harvest.low > 0 ? expenses / harvest.low : null,
    priceMarginPct: computePercentage(pricePerTon - minimum, pricePerTon),
  };
}

/**
 * Tell in which cases the expenses are recovered.
 * @param {HarvestCases} profit Profit of each case.
 * @return {ProfitOutcome} The outcome.
 */
export function classifyOutcome({low, center, high}) {
  if (low >= 0) return 'always';
  if (center >= 0) return 'usually';
  return high > 0 ? 'only_high' : 'never';
}

/**
 * @fileoverview Estimate what the forecast harvest would leave with the
 * expenses and the price of the person: the button that opens the calculator
 * and its panel.
 */

import {messages} from '../i18n/index.js';
import {
  groupPesos,
  parseAmount,
  parseMoney,
  parsePesos,
  writeAmount,
} from '../services/amounts.js';
import {
  classifyOutcome,
  computeProfit,
  estimateHarvest,
  GREEN_KG,
  PARCHMENT_KG,
  UNITS_PER_TON,
} from '../services/profitability.js';
import {convertToTimesInTen} from '../services/summaries.js';
import {h} from './dom.js';
import {drawIcon, drawProfitBar, drawTenDots} from './marks.js';

/**
 * @import {
 *   Assessment, Currency, ForecastYear, HarvestCases, PriceUnit, Profit,
 *   ProfitDraft, ProfitDrafts, ProfitField, SheetContent, YieldForecast,
 * } from '../types.js'
 */

/**
 * @typedef {object} ProfitSheetOptions
 * @property {Assessment} assessment Answer of the API.
 * @property {YieldForecast} forecast Forecast of the year on view.
 * @property {ForecastYear} test How often the forecast of that year was right.
 * @property {ProfitDrafts} drafts What the person typed, which the panel
 *     changes.
 * @property {() => void} onChange Called when a figure changes.
 */

/** @type {Currency[]} */
const CURRENCIES = ['pesos', 'dollars'];
/** @type {PriceUnit[]} */
const UNITS = ['ton', 'kilo'];
/** Stop the numbers before they lose digits. */
const MAX_LENGTH = 18;

/**
 * Compute the result of the figures that the person typed.
 * @param {Assessment} assessment Answer of the API.
 * @param {YieldForecast} forecast Forecast of the year.
 * @param {ProfitDrafts} drafts What the person typed.
 * @return {{harvest: HarvestCases, profit: Profit|null}} Tons that would be
 *     sold, and what they leave if no figure is missing.
 */
function computeResult({crop}, forecast, {crops, currency}) {
  const {hectares, [currency]: money} = crops[crop];
  const harvest = estimateHarvest(crop, forecast, hectares);
  const {expenses, pricePerTon} = money;
  return {harvest, profit: computeProfit(harvest, expenses, pricePerTon)};
}

/**
 * Create the button that opens the calculator. It also gives the last result.
 * @param {Assessment} assessment Answer of the API.
 * @param {ProfitDrafts} drafts What the person typed.
 * @param {(forecast: YieldForecast, onChange: () => void) => void
 *     } onOpen Opens the panel for a year. It must report the changes.
 * @return {{node: HTMLElement, show: (forecast: YieldForecast) => void}} The
 *     button, and how to change its year.
 */
export function createProfitButton(assessment, drafts, onOpen) {
  const {PROFIT} = messages;
  /** @type {YieldForecast|undefined} */
  let forecast;
  const headline = h('span', {class: 'headline'});
  /**
   * Write the result of the year.
   * @return {void}
   */
  const write = () => {
    const profit =
      forecast && computeResult(assessment, forecast, drafts).profit?.center;
    headline.textContent =
      forecast && profit !== undefined
        ? PROFIT.headline(
            forecast.year,
            messages.formatMoney(profit, drafts.currency),
            profit < 0,
          )
        : '';
  };
  const attributes = {
    'type': 'button',
    'class': 'primary',
    'aria-haspopup': 'dialog',
    'onclick': () => forecast && onOpen(forecast, write),
  };
  return {
    node: h(
      'button',
      attributes,
      drawIcon('calculator'),
      h('span', {}, PROFIT.open, headline),
    ),
    show: (next) => {
      forecast = next;
      write();
    },
  };
}

/**
 * Create the buttons to choose one of a few options.
 * @template {string} T
 * @param {T[]} options Options.
 * @param {Record<T, string>} names Name of each one.
 * @param {string} label What is chosen.
 * @param {{group: string, button: string|null}} styles Classes.
 * @param {(option: T) => void} onPick Receives the chosen one.
 * @return {{node: HTMLElement, show: (option: T) => void}} The buttons, and how
 *     to mark the chosen one.
 */
function createOptions(options, names, label, styles, onPick) {
  const buttons = options.map((option) =>
    h(
      'button',
      {type: 'button', class: styles.button, onclick: () => onPick(option)},
      names[option],
    ),
  );
  const attributes = {'role': 'group', 'aria-label': label};
  return {
    node: h('div', {class: styles.group, ...attributes}, buttons),
    show: (chosen) => {
      buttons.forEach((button, i) => {
        button.setAttribute('aria-pressed', String(options[i] === chosen));
      });
    },
  };
}

/**
 * Create a field for an amount, with its hint below.
 * @param {string} name Identifier of the field.
 * @param {(text: string) => string} onType Receives what the person typed and
 *     returns how to write it.
 * @return {{node: HTMLElement, input: HTMLInputElement, label: HTMLElement,
 *     symbol: HTMLElement, hint: HTMLElement}} The field and its parts, all of
 *     them empty.
 */
function createAmountField(name, onType) {
  const attributes = {
    name,
    'id': `profit-${name}`,
    'type': 'text',
    'inputmode': 'decimal',
    'autocomplete': 'off',
    'maxlength': MAX_LENGTH,
    'aria-describedby': `profit-${name}-hint`,
  };
  const input = /** @type {HTMLInputElement} */ (h('input', attributes));
  input.addEventListener('input', () => {
    const text = onType(input.value);
    if (text === input.value) return;
    // Keep the cursor after the same digit when the marks move.
    const after = input.value.length - (input.selectionEnd ?? 0);
    input.value = text;
    const cursor = Math.max(text.length - after, 0);
    input.setSelectionRange(cursor, cursor);
  });
  const label = h('label', {for: input.id});
  const symbol = h('span', {'class': 'symbol', 'aria-hidden': 'true'});
  const hint = h('p', {id: `profit-${name}-hint`, class: 'hint'});
  const box = h('div', {class: 'amount'}, symbol, input);
  return {
    node: h('div', {class: 'field'}, label, box, hint),
    input,
    label,
    symbol,
    hint,
  };
}

/**
 * Show the profit of the low and the high harvest around zero.
 * @param {Profit} profit The result.
 * @param {Currency} currency Its currency.
 * @return {HTMLElement} The drawing and its explanation.
 */
function createCases(profit, currency) {
  const {PROFIT} = messages;
  const {low, high} = profit;
  const [lowText, highText] = [low, high].map((value) =>
    messages.formatMoney(value, currency),
  );
  return h(
    'section',
    {class: 'cases'},
    h(
      'p',
      {class: 'soft'},
      PROFIT.share(Math.abs(profit.returnPct), profit.center < 0),
    ),
    drawProfitBar(profit),
    h(
      'div',
      {class: 'case-ends'},
      h(
        'p',
        {},
        h('span', {class: 'soft'}, PROFIT.low),
        h('strong', {}, PROFIT.result(lowText, low < 0)),
      ),
      h(
        'p',
        {},
        h('span', {class: 'soft'}, PROFIT.high),
        h('strong', {}, PROFIT.result(highText, high < 0)),
      ),
    ),
    h(
      'p',
      {},
      h(
        'strong',
        {},
        PROFIT.outcome(classifyOutcome(profit), lowText, highText),
      ),
    ),
  );
}

/**
 * Show the lowest price that recovers the expenses.
 * @param {Profit} profit The result.
 * @param {Currency} currency Its currency.
 * @param {PriceUnit} unit Unit of the price.
 * @return {HTMLElement} The section.
 */
function createMinimum(profit, currency, unit) {
  const {PROFIT} = messages;
  /**
   * Write a price in the chosen unit.
   * @param {number} perTon Price of a ton.
   * @return {string} The price.
   */
  const write = (perTon) =>
    messages.formatMinimum(perTon / UNITS_PER_TON[unit], currency);
  const {lowMinimumPerTon: low} = profit;
  return h(
    'section',
    {class: 'minimum'},
    h('h3', {}, PROFIT.minimum),
    h(
      'p',
      {},
      h('strong', {class: 'minimum-price'}, write(profit.minimumPerTon)),
      ` ${PROFIT.per[unit]}`,
    ),
    h('p', {}, PROFIT.margin(profit.priceMarginPct)),
    low === null
      ? null
      : h('p', {class: 'soft'}, PROFIT.lowMinimum(write(low))),
  );
}

/**
 * Tell how often the harvest was between the low one and the high one.
 * @param {ForecastYear} test How often the forecast was right.
 * @return {HTMLElement} The section.
 */
function createAccuracy({coverage_pct: coverage, worst_coverage_pct: worst}) {
  const {PROFIT} = messages;
  const times = convertToTimesInTen(coverage);
  return h(
    'section',
    {class: 'profit-accuracy'},
    drawTenDots(times),
    h('strong', {}, PROFIT.right(times, coverage)),
    h('p', {class: 'soft'}, PROFIT.worst(worst)),
  );
}

/**
 * Create a part that opens when it is touched.
 * @param {HTMLElement|string} title Title.
 * @param {...Node} content What it hides.
 * @return {HTMLElement} The part.
 */
function createFold(title, ...content) {
  return h('details', {class: 'fold'}, h('summary', {}, title), content);
}

/**
 * List the figures that the person has not typed.
 * @param {ProfitDraft} draft Figures of the crop.
 * @param {Currency} currency Currency in use.
 * @return {ProfitField[]} The missing ones.
 */
function listMissing(draft, currency) {
  const {hectares, [currency]: money} = draft;
  /** @type {Record<ProfitField, number>} */
  const values = {
    hectares,
    expenses: money.expenses,
    price: money.pricePerTon,
  };
  const names = /** @type {ProfitField[]} */ (Object.keys(values));
  return names.filter((name) => !values[name]);
}

/** Control the panel of the calculator. */
class ProfitCalculator {
  /**
   * Create the fields with what the person had typed.
   * @param {ProfitSheetOptions} options Forecast, figures and events.
   */
  constructor(options) {
    this.options_ = options;
    const {assessment, drafts} = options;
    this.draft_ = drafts.crops[assessment.crop];
    this.summary_ = h('div', {'class': 'summary', 'aria-live': 'polite'});
    this.cases_ = h('div', {class: 'stack'});
    this.details_ = h('div', {class: 'stack'});
    this.otherTitle_ = h('span');
    const {PROFIT} = messages;
    this.currencies_ = createOptions(
      CURRENCIES,
      PROFIT.currencies,
      PROFIT.currency,
      {group: 'segments', button: null},
      (currency) => {
        drafts.currency = currency;
        this.fill_();
        this.draw_();
      },
    );
    this.units_ = createOptions(
      UNITS,
      PROFIT.units,
      PROFIT.priceUnit,
      {group: 'chips', button: 'chip'},
      (unit) => {
        this.draft_.unit = unit;
        this.fill_();
        this.draw_();
      },
    );
    this.hectares_ = createAmountField('hectares', (text) => {
      this.draft_.hectares = parseAmount(text);
      this.draw_();
      return text;
    });
    this.expenses_ = createAmountField('expenses', (text) =>
      this.readMoney_(text, (value) => {
        this.money_.expenses = value;
      }),
    );
    this.price_ = createAmountField('price', (text) =>
      this.readMoney_(text, (value) => {
        this.money_.pricePerTon = value * UNITS_PER_TON[this.draft_.unit];
      }),
    );
    this.rate_ = createAmountField('rate', (text) => {
      drafts.pesosPerDollar = parsePesos(text, messages.formatNumber);
      this.draw_();
      return groupPesos(text, messages.formatNumber);
    });
    this.hectares_.label.textContent = PROFIT.hectares;
    this.expenses_.label.textContent = PROFIT.expenses;
    this.rate_.label.textContent = PROFIT.exchangeRate;
    this.fill_();
    this.draw_();
  }

  /**
   * Give the figures in the currency in use.
   * @return {import('../types.js').MoneyDraft} The figures.
   * @private
   */
  get money_() {
    return this.draft_[this.options_.drafts.currency];
  }

  /**
   * Read an amount of money, store it and write the result again.
   * @param {string} text What the person typed.
   * @param {(value: number) => void} store Keeps the amount.
   * @return {string} How to write it.
   * @private
   */
  readMoney_(text, store) {
    const {currency} = this.options_.drafts;
    store(parseMoney(text, currency, messages.formatNumber));
    this.draw_();
    return currency === 'pesos'
      ? groupPesos(text, messages.formatNumber)
      : text;
  }

  /**
   * Write the stored figures in the fields.
   * @return {void}
   * @private
   */
  fill_() {
    const {PROFIT, formatNumber} = messages;
    const {currency, pesosPerDollar} = this.options_.drafts;
    const {hectares, unit} = this.draft_;
    const {expenses, pricePerTon} = this.money_;
    const price = pricePerTon / UNITS_PER_TON[unit];
    this.currencies_.show(currency);
    this.units_.show(unit);
    this.price_.label.textContent = `${PROFIT.price} ${PROFIT.per[unit]}`;
    this.hectares_.input.value = writeAmount(hectares, formatNumber);
    this.expenses_.input.value = writeAmount(expenses, formatNumber);
    this.price_.input.value = writeAmount(price, formatNumber);
    this.rate_.input.value = writeAmount(pesosPerDollar, formatNumber);
    for (const {symbol} of [this.expenses_, this.price_]) {
      symbol.textContent = messages.CURRENCY_SYMBOL[currency];
    }
  }

  /**
   * Write everything that depends on the figures.
   * @return {void}
   * @private
   */
  draw_() {
    const {PROFIT} = messages;
    const {assessment, forecast, drafts, test, onChange} = this.options_;
    const {harvest, profit} = computeResult(assessment, forecast, drafts);
    const {currency} = drafts;
    const {hectares, unit} = this.draft_;
    const {expenses} = this.money_;
    this.hectares_.hint.textContent = hectares
      ? PROFIT.harvest(harvest.low, harvest.high, unit)
      : PROFIT.hectaresHint;
    this.expenses_.hint.textContent =
      expenses && hectares && hectares !== 1
        ? PROFIT.perHectare(messages.formatMoney(expenses / hectares, currency))
        : PROFIT.expensesHint;
    this.price_.hint.textContent = PROFIT.product[assessment.crop];
    if (profit) {
      this.summary_.replaceChildren(
        h('p', {}, profit.center < 0 ? PROFIT.loss : PROFIT.gain),
        h(
          'p',
          {class: 'summary-value'},
          messages.formatMoney(profit.center, currency),
        ),
      );
      this.cases_.replaceChildren(createCases(profit, currency));
      this.details_.replaceChildren(
        createMinimum(profit, currency, unit),
        createAccuracy(test),
      );
    } else {
      const missing = listMissing(this.draft_, currency);
      this.summary_.replaceChildren(
        h('p', {class: 'summary-question'}, PROFIT.question),
      );
      this.cases_.replaceChildren(
        h(
          'p',
          {class: 'soft'},
          missing.length ? PROFIT.missing(missing) : messages.NO_DATA,
        ),
      );
      this.details_.replaceChildren();
    }
    this.convert_(profit);
    onChange();
  }

  /**
   * Write the result in the other currency, with the rate of the person.
   * @param {Profit|null} profit The result, if there is one.
   * @return {void}
   * @private
   */
  convert_(profit) {
    const {PROFIT} = messages;
    const {currency, pesosPerDollar: rate} = this.options_.drafts;
    const other = currency === 'pesos' ? 'dollars' : 'pesos';
    this.otherTitle_.textContent = PROFIT.seeIn(other);
    if (!profit || !rate) {
      this.rate_.hint.textContent = PROFIT.exchangeRateHint;
      return;
    }
    const {center} = profit;
    const value = other === 'dollars' ? center / rate : center * rate;
    this.rate_.hint.textContent = PROFIT.converted(
      messages.formatMoney(value, other),
      center < 0,
    );
  }

  /**
   * Give what goes in the panel.
   * @return {SheetContent} Title, summary and content.
   */
  render() {
    const {PROFIT} = messages;
    const {assessment, forecast} = this.options_;
    const {crop, municipality} = assessment;
    return {
      title: PROFIT.title(crop, municipality, forecast.year),
      summary: this.summary_,
      content: [
        this.cases_,
        this.currencies_.node,
        this.hectares_.node,
        this.expenses_.node,
        this.price_.node,
        this.units_.node,
        this.details_,
        h(
          'div',
          {},
          createFold(this.otherTitle_, this.rate_.node),
          createFold(
            PROFIT.whichExpenses,
            h('p', {}, PROFIT.whichExpensesDetail),
          ),
          createFold(
            PROFIT.method,
            h('p', {}, PROFIT.methodDetail(crop, GREEN_KG, PARCHMENT_KG)),
          ),
        ),
        h('p', {class: 'hint'}, PROFIT.limits),
      ],
    };
  }
}

/**
 * Create the panel of the calculator.
 * @param {ProfitSheetOptions} options Forecast, figures and events.
 * @return {SheetContent} What goes in the panel.
 */
export function createProfitSheet(options) {
  return new ProfitCalculator(options).render();
}

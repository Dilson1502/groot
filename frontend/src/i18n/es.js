/**
 * @fileoverview Write every text of the page in Spanish, the language of most
 * of its readers. It has the same exports as `en.js`.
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

/** Name the score of choosing at random between two, in %. */
const CHANCE_PCT = 50;
const LOCALE = 'es-CO';

/**
 * List the texts of `index.html` by the value of their `data-text` attribute.
 * @type {Record<string, string>}
 */
export const STATIC_TEXT = {
  pageTitle: 'Café y cacao en Colombia: ¿cómo rinde tu zona?',
  skipToResult: 'Ir al resultado',
  brand: 'Café y cacao',
  change: 'Cambiar',
  heading: '¿Cómo rinde tu zona?',
  cropLegend: 'Cultivo',
  coffeeOption: 'Café',
  cocoaOption: 'Cacao',
  search: 'Busca tu municipio',
  orChoose: 'o elige',
  departmentLabel: 'Departamento',
  municipalityLabel: 'Municipio',
  exploreTab: 'Explorar',
  compareTab: 'Comparar',
  guideTab: 'Cómo leer',
  guideTitle: 'Cómo leer los resultados',
};

/** Write a number, with the decimals that are asked for. */
export const formatNumber = createNumberFormatter(LOCALE);

/** Write the harvest in kilos in multiples of this number. */
const KILO_ROUNDING = 10;

/**
 * Write this before the amounts of each currency.
 * @type {Record<Currency, string>}
 */
export const CURRENCY_SYMBOL = {pesos: '$\u00a0', dollars: 'US$\u00a0'};

/** @type {import('./format.js').MoneyStyle} */
const MONEY = {
  formatNumber,
  symbols: CURRENCY_SYMBOL,
  millions: 'millones',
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
 * @return {string} Text such as "80 %".
 */
export function formatPercent(value) {
  return `${formatNumber(value)}\u00a0%`;
}

/**
 * Write a yield with its unit.
 * @param {number} value Yield.
 * @return {string} Text such as "1,05 t/ha".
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
  return `${middle} (intervalo del 95%: ${start} a ${end})`;
}

/**
 * Choose the conjunction that sounds right before a name.
 * @param {string} name Name that follows.
 * @return {string} "e" before the sound of an "i", and "y" otherwise.
 */
function chooseConjunction(name) {
  return /^h?[ií](?!e)/i.test(name) ? 'e' : 'y';
}

/** @type {string} */
export const NO_DATA = 'sin dato';

/** @type {Record<Crop, string>} */
export const CROP = {coffee: 'café', cocoa: 'cacao'};

/** @type {Record<YieldClass, string>} */
export const YIELD_CLASS = {low: 'bajo', medium: 'medio', high: 'alto'};

/** @type {Record<SuitabilityClass, string>} */
export const SUITABILITY = {
  high: 'Alta',
  medium: 'Media',
  low: 'Baja',
  unsuitable: 'No apta',
  excluded: 'Exclusión legal',
};

/** @type {Record<Quality, string>} */
export const QUALITY = {
  good: 'Buenos',
  fair: 'Regulares',
  low: 'Débiles',
  insufficient: 'Muy pocos',
};

/** @type {Record<Quality, string>} */
const QUALITY_DETAIL = {
  good:
    'Buenos: menos de una cuarta parte de los años tiene datos copiados, ' +
    'ajustados o descartados.',
  fair:
    'Regulares: entre una cuarta parte y la mitad de los años tiene datos ' +
    'copiados, ajustados o descartados.',
  low:
    'Débiles: la mitad de los años o más tiene datos copiados, ajustados o ' +
    'descartados.',
  insufficient: 'Muy pocos: hay menos de cinco años de datos.',
};

/**
 * Explain the flags that keep a value; the empty one is the usual case.
 * @type {Record<string, string>}
 */
export const RECORD_FLAG = {
  '': 'Dato propio del año',
  'copied': 'Repite el año anterior',
  'adjusted': 'Ajuste general, igual en casi todo el país',
};

/**
 * Explain the reasons to discard a record.
 * @type {Record<string, string>}
 */
export const DISCARD_REASON = {
  no_harvest: 'Descartado: sin área cosechada',
  no_production: 'Descartado: sin producción',
  scale_error:
    'Descartado: rendimientos multiplicados por 10 en el departamento',
  above_maximum: 'Descartado: rendimiento demasiado alto para ser real',
};

/** @type {Record<string, string>} */
const SOURCE = {
  eva_old: 'EVA 2007-2018, Ministerio de Agricultura',
  eva_new: 'EVA desde 2019, UPRA',
  suitability_coffee: 'Aptitud para café, UPRA',
  suitability_cocoa: 'Aptitud para cacao, UPRA',
  municipalities: 'Municipios (DIVIPOLA), DANE',
  temperature: 'Temperatura, NASA POWER',
  rainfall: 'Lluvia, CHIRPS v3',
  elevation: 'Altitud SRTM, OpenTopoData',
  outline: 'Contorno del país, Natural Earth',
};

const OUTSIDE_COLOMBIA =
  'Ese punto está fuera de Colombia. Escribe latitud y longitud, por ' +
  'ejemplo 1.85, -76.05.';
const UNAVAILABLE =
  'No se pudieron cargar los datos. Inténtalo de nuevo en un momento.';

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
    return `Parecen invertidas: primero va la latitud. Prueba con ${point}.`;
  }
  if (code === 'positive_longitude') {
    return `En Colombia la longitud es negativa. Prueba con ${point}.`;
  }
  return UNAVAILABLE;
}

export const SHEET = {
  close: 'Cerrar',
};

export const PICKER = {
  search: 'Busca tu municipio',
  another: 'Buscar otro municipio',
  departments: 'Departamentos',
  choose: 'Elegir',
  none: 'Sin resultados',
  /**
   * Tell that the municipality has no records of a crop.
   * @param {Crop} crop Crop.
   * @param {Place} municipality Municipality.
   * @return {string} A sentence.
   */
  missing(crop, municipality) {
    const name = convertToTitleCase(municipality.name);
    return `No hay registros de ${CROP[crop]} en ${name}.`;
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
      ? `Mapa de Colombia con ${formatPlaceName(municipality)}`
      : 'Mapa de Colombia';
  },
};

export const PLOT = {
  title: 'Tu lote (opcional)',
  seat: 'Centro urbano (DANE)',
  /**
   * Tell that the point of the person is in use.
   * @param {Point} point Coordinates.
   * @return {string} The label.
   */
  ownPoint({lat, lon}) {
    return `Tu punto (${lat}, ${lon})`;
  },
  intro:
    'Si no escribes nada, usamos el centro urbano (coordenadas del DANE) y ' +
    'su altitud (SRTM). Tu punto afina el nivel de la zona y la altitud. ' +
    'La historia y la predicción siguen siendo del municipio.',
  coordinates: 'Latitud, longitud',
  elevation: 'Altitud (m)',
  save: 'Usar este punto',
  reset: 'Volver al centro urbano',
  invalidCoordinates: 'Escribe latitud y longitud, por ejemplo 1.85, -76.05.',
  /**
   * Explain the valid elevations.
   * @param {number} max Highest elevation.
   * @return {string} The message.
   */
  invalidElevation(max) {
    return `La altitud va de 0 a ${formatNumber(max)} metros.`;
  },
  /**
   * Tell that the point is nearer to another municipality.
   * @param {Place} municipality The other one.
   * @return {string} A sentence.
   */
  nearer(municipality) {
    return `Ese punto queda más cerca de ${formatPlaceName(municipality)}.`;
  },
  /**
   * Offer to change to the other municipality.
   * @param {Place} municipality The other one.
   * @return {string} The label of the button.
   */
  changeTo(municipality) {
    return `Cambiar a ${convertToTitleCase(municipality.name)}`;
  },
  /**
   * Offer to keep the municipality.
   * @param {Place} municipality Chosen municipality.
   * @return {string} The label of the button.
   */
  stayIn(municipality) {
    return `Seguir en ${convertToTitleCase(municipality.name)}`;
  },
};

export const LEVEL = {
  title: 'Nivel de la zona',
  /** @type {Record<YieldClass, string>} */
  name: {
    low: 'Rinde poco',
    medium: 'Rinde medio',
    high: 'Rinde alto',
  },
  against: 'frente a otras zonas del país',
  none: 'Sin nivel de zona',
  tooFar: 'No hay datos cerca',
  /**
   * Tell in a few words why a crop has no levels.
   * @param {Crop} crop Crop.
   * @return {string} The reason.
   */
  notReliable(crop) {
    return `En ${CROP[crop]} no es confiable`;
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
      `En los ${count} municipios con ${CROP[crop]} más cercanos, el ` +
      `rendimiento habitual ha estado entre ${low} y ` +
      `${formatTons(zone.high_t_ha)}. El promedio nacional es ` +
      `${formatTons(zone.national_t_ha)}.`
    );
  },
  periodHeaders: ['En t/ha', 'Nivel', 'Promedio', 'Rango', 'País'],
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
      range.map((v) => formatNumber(v, 2)).join(' a '),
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
      'La zona cambió de nivel: su rendimiento era ' +
      `${YIELD_CLASS[before]} en ${labels.old} y es ${YIELD_CLASS[after]} en ` +
      `${labels.new}. En ${changeYear} también cambió la forma de reportar ` +
      'los datos, así que el cambio puede no ser real.'
    );
  },
  moderate:
    'El nivel ordena las zonas con una precisión moderada. Las toneladas ' +
    'describen lo que reportaron los municipios vecinos; no predicen tu ' +
    'cosecha.',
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
      `El municipio con ${CROP[crop]} más cercano es ` +
      `${formatPlaceName(nearest)}, a ${distance} km. A más de ${maxKm} km no ` +
      'clasificamos la zona, porque nada de lo observado la representa.'
    );
  },
  /**
   * Explain why a crop has no levels.
   * @param {Crop} crop Crop.
   * @return {string} A paragraph.
   */
  notSupportedDetail(crop) {
    return (
      'Al probarlo con años posteriores, los municipios vecinos no sirvieron ' +
      `para saber dónde rinde más el ${CROP[crop]}. Por eso no mostramos ` +
      'un nivel.'
    );
  },
};

export const FORECAST = {
  years: 'Año de la predicción',
  /**
   * Title a predicted year.
   * @param {number} year Year.
   * @return {string} The title.
   */
  predicted(year) {
    return `Predicción ${year}`;
  },
  /**
   * Title a year with data.
   * @param {number} year Year.
   * @return {string} The title.
   */
  reported(year) {
    return `Reportado en ${year}`;
  },
  /**
   * Write the central value.
   * @param {number} value Yield.
   * @return {string} The value with its name.
   */
  center(value) {
    return `Centro: ${formatNumber(value, 2)}`;
  },
  /**
   * Tell how often the limits were right.
   * @param {number} times Times out of ten, rounded.
   * @param {number} percentage Exact percentage.
   * @return {string} The accuracy.
   */
  right(times, percentage) {
    const exact = formatPercent(percentage);
    return `Acierta ${times} de cada 10 (${exact})`;
  },
  /**
   * Tell how often the limits were right, in fewer words.
   * @param {number} percentage Percentage.
   * @return {string} The accuracy.
   */
  accuracy(percentage) {
    return `Acierto: ${formatPercent(percentage)}`;
  },
  /**
   * Tell how often they were right in the worst year.
   * @param {number} percentage Percentage.
   * @return {string} The accuracy of that year.
   */
  worst(percentage) {
    return `Peor año: ${formatPercent(percentage)}`;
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
      `Historia y predicción del rendimiento de ${CROP[crop]} en ${name}. ` +
      'Los datos están en «Ver tabla».'
    );
  },
  average: 'Promedio del municipio, no de tu lote ni de una siembra nueva.',
  showTable: 'Ver tabla',
  copied:
    'El último dato repite el del año anterior. Si los límites están muy ' +
    'juntos, puede ser por los datos copiados y no por más certeza.',
  /**
   * Tell that the municipality has no forecast.
   * @param {number} year Predicted year.
   * @return {string} A sentence.
   */
  missing(year) {
    return (
      `No hay predicción para ${year}, porque el municipio no tiene un dato ` +
      `válido en ${year - 1}.`
    );
  },
};

export const PROFIT = {
  open: 'Calcular rentabilidad',
  question: '¿Cuánto podrías ganar?',
  /**
   * Title the panel.
   * @param {Crop} crop Crop.
   * @param {Place} municipality Municipality.
   * @param {number} year Predicted year.
   * @return {string} The title.
   */
  title(crop, municipality, year) {
    const name = convertToTitleCase(municipality.name);
    return `${convertToTitleCase(CROP[crop])} en ${name}, ${year}`;
  },
  /**
   * Tell the result in few words, under the button.
   * @param {number} year Predicted year.
   * @param {string} amount Money.
   * @param {boolean} isLoss Whether the money is lost.
   * @return {string} The result.
   */
  headline(year, amount, isLoss) {
    return `${year}: ${isLoss ? 'pérdida' : 'ganancia'} cerca de ${amount}`;
  },
  gain: 'Ganarías cerca de',
  loss: 'Perderías cerca de',
  /**
   * Compare the profit with the expenses.
   * @param {number} percentage Percentage of the expenses.
   * @param {boolean} isLoss Whether it is a loss.
   * @return {string} A sentence.
   */
  share(percentage, isLoss) {
    const share = formatPercent(percentage);
    return isLoss
      ? `Pierdes el ${share} de lo que gastas`
      : `${share} sobre lo que gastas`;
  },
  low: 'Cosecha baja',
  high: 'Cosecha alta',
  /**
   * Tell the profit of a case.
   * @param {string} amount Money.
   * @param {boolean} isLoss Whether it is lost.
   * @return {string} The result.
   */
  result(amount, isLoss) {
    return `${isLoss ? 'Pierdes' : 'Ganas'} ${amount}`;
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
      always: `Aun con la cosecha baja ganarías ${low}, a ese precio.`,
      usually: `Si la cosecha sale baja, perderías ${low}.`,
      only_high:
        'Con la cosecha central no recuperas los gastos; con la alta ' +
        `ganarías ${high}.`,
      never: 'Ni con la cosecha alta recuperas los gastos, a ese precio.',
    }[outcome];
  },
  currency: 'Moneda',
  /** @type {Record<Currency, string>} */
  currencies: {pesos: 'Pesos', dollars: 'Dólares'},
  hectares: 'Hectáreas en producción',
  hectaresHint: 'Solo las que ya dan cosecha.',
  /**
   * Tell the harvest of those hectares.
   * @param {number} low Tons, with the lower limit.
   * @param {number} high Tons, with the upper limit.
   * @param {PriceUnit} unit Unit to use.
   * @return {string} A sentence.
   */
  harvest(low, high, unit) {
    const [from, to] = [low, high].map((tons) => formatHarvest(tons, unit));
    const name = unit === 'ton' ? 'toneladas' : 'kilos';
    return `Cosecha estimada: ${from} a ${to} ${name}`;
  },
  expenses: 'Gastos del año, en total',
  expensesHint: 'Lo que gastas en un año en esas hectáreas.',
  /**
   * Tell the expenses of each hectare.
   * @param {string} amount Money.
   * @return {string} A sentence.
   */
  perHectare(amount) {
    return `Son ${amount} por hectárea`;
  },
  price: 'Precio de venta',
  priceUnit: 'Unidad del precio',
  /** @type {Record<PriceUnit, string>} */
  units: {ton: 'Por tonelada', kilo: 'Por kilo'},
  /** @type {Record<PriceUnit, string>} */
  per: {ton: 'por tonelada', kilo: 'por kilo'},
  /** @type {Record<Crop, string>} */
  product: {
    coffee: 'De café pergamino seco, como lo compran.',
    cocoa: 'De cacao en grano seco.',
  },
  /**
   * Ask for the figures that are missing.
   * @param {ProfitField[]} fields Missing ones, at least one.
   * @return {string} A sentence.
   */
  missing(fields) {
    const names = {
      hectares: 'las hectáreas',
      expenses: 'tus gastos',
      price: 'el precio',
    };
    const list = new Intl.ListFormat(LOCALE).format(
      fields.map((field) => names[field]),
    );
    return `Escribe ${list} para ver el resultado aquí.`;
  },
  minimum: 'Precio mínimo para no perder',
  /**
   * Compare the price with the lowest one.
   * @param {number} percentage How far the price is, in % of it. It is negative
   *     when the price is lower.
   * @return {string} A sentence.
   */
  margin(percentage) {
    return percentage < 0
      ? `Tu precio tendría que subir un ${formatPercent(Math.ceil(-percentage))}.`
      : `Tu precio podría bajar un ${formatPercent(Math.floor(percentage))} ` +
          'antes de perder.';
  },
  /**
   * Tell the lowest price of the low harvest.
   * @param {string} amount Money.
   * @return {string} A sentence.
   */
  lowMinimum(amount) {
    return `Si la cosecha sale baja: ${amount}`;
  },
  /**
   * Tell how often the harvest was between the low one and the high one.
   * @param {number} times Times out of ten, rounded.
   * @param {number} percentage Exact percentage.
   * @return {string} A sentence.
   */
  right(times, percentage) {
    return (
      `La cosecha cayó entre la baja y la alta ${times} de cada 10 veces ` +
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
      `Peor año: ${formatPercent(percentage)}. El precio también puede ` +
      'cambiar, y la aplicación no lo predice.'
    );
  },
  /**
   * Offer the result in the other currency.
   * @param {Currency} currency The other currency.
   * @return {string} The label.
   */
  seeIn(currency) {
    return `Ver también en ${currency === 'pesos' ? 'pesos' : 'dólares'}`;
  },
  exchangeRate: 'Pesos por un dólar',
  exchangeRateHint: 'Escribe la tasa de cambio que quieras usar.',
  /**
   * Tell the result in the other currency.
   * @param {string} amount Money.
   * @param {boolean} isLoss Whether it is lost.
   * @return {string} A sentence.
   */
  converted(amount, isLoss) {
    return `${isLoss ? 'Perderías' : 'Ganarías'} cerca de ${amount}.`;
  },
  whichExpenses: 'Qué gastos incluir',
  whichExpensesDetail:
    'Abonos, control de plagas, mano de obra, recolección, beneficio o ' +
    'fermentación, secado y transporte. No incluyas lo que costó sembrar.',
  method: 'Cómo se calcula',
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
        ? `El rendimiento está en café verde: ${green} kg de verde salen de ` +
          `unos ${parchment} kg de pergamino seco, y así se convierte.`
        : 'El rendimiento está en grano seco.';
    return (
      `Cosecha por precio, menos los gastos. ${unit} Los gastos se dejan ` +
      'iguales en los tres casos, aunque recoger menos también cuesta menos.'
    );
  },
  limits:
    'Usa el promedio del municipio, no el de tu lote. Es una cuenta para ' +
    'orientarte, no un consejo de inversión. Tus cifras no salen de este ' +
    'aparato.',
};

export const TABLE = {
  title: 'Historia y predicción',
  headers: ['Año', 't/ha', 'Hectáreas', 'Dato'],
  /**
   * Describe a predicted year.
   * @param {YieldForecast} forecast Forecast of the year.
   * @return {string} Central value and inner band.
   */
  forecast({yield_t_ha: center, inner_low_t_ha: low, inner_high_t_ha: high}) {
    const middle = formatNumber(center, 2);
    const band = formatRange(low, high);
    return `Predicción. Centro: ${middle}; banda interior: ${band}`;
  },
};

export const RELIABILITY = {
  title: '¿Cuánto acierta?',
  intro:
    'Predijimos años pasados sin ver el dato real. Estas veces cayó dentro ' +
    'del rango:',
  /**
   * Name the figure of all the years.
   * @param {number} count Past years of the test.
   * @return {string} The label.
   */
  all(count) {
    return `${count} años probados`;
  },
  /**
   * Name the figure of the worst year.
   * @param {number} year The year.
   * @return {string} The label.
   */
  worst(year) {
    return `El peor, ${year}`;
  },
  /**
   * Compare the central value with repeating the previous year.
   * @param {ForecastValidation} validation Test of the forecast.
   * @return {string} A sentence.
   */
  center({ci_low: low}) {
    return low > 0
      ? 'El valor central acierta más que repetir el dato del año anterior.'
      : 'No está demostrado que el valor central acierte más que repetir el ' +
          'dato del año anterior: fíjate en los límites, no en un solo número.';
  },
  yearsAhead:
    'El porcentaje se mantiene parecido porque, en promedio, los límites se ' +
    'abren con cada año, no porque se sepa más. No mostramos más años ' +
    'porque no pasaron nuestra prueba con datos pasados.',
};

export const SUITABILITY_SHEET = {
  title: 'Aptitud',
  highOrMedium: 'alta o media',
  intro:
    'Parte del municipio en cada clase, según la UPRA. Tu lote puede estar ' +
    'en cualquiera.',
  missing: 'La UPRA no publica la aptitud de este municipio.',
  link: 'Consulta el punto exacto en el mapa de la UPRA',
};

export const RAINFALL = {
  title: 'Lluvia',
  yearly: 'al año',
  source: 'Lluvia promedio de cada mes, en milímetros (CHIRPS).',
  months: [
    'Ene',
    'Feb',
    'Mar',
    'Abr',
    'May',
    'Jun',
    'Jul',
    'Ago',
    'Sep',
    'Oct',
    'Nov',
    'Dic',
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
  title: 'Altitud',
  aboveSea: 'sobre el mar',
  /**
   * Write an elevation.
   * @param {number} meters Elevation.
   * @return {string} The elevation with its unit.
   */
  meters(meters) {
    return `${formatNumber(meters)} m`;
  },
  ofSeat: 'Es la del centro urbano, no la de tu lote (SRTM).',
  ofPlot: 'Es la que escribiste para tu lote.',
  noSeat: 'No conocemos la altitud del centro urbano.',
  noPlot: 'Escribe la altitud de tu lote para compararla con la zona.',
  /**
   * Describe the elevation of the neighbors.
   * @param {ElevationRange} range Lowest and highest elevation.
   * @return {string} A sentence.
   */
  neighbors({min_m: min, max_m: max}) {
    return (
      'Las cabeceras de los municipios vecinos están entre ' +
      `${formatNumber(min)} y ${formatNumber(max)} m sobre el nivel del mar.`
    );
  },
  /**
   * Compare the plot with the neighbors.
   * @param {number} elevation Elevation of the plot.
   * @param {ElevationRange} range Lowest and highest elevation.
   * @return {string} One or two sentences.
   */
  comparison(elevation, {min_m: min, max_m: max}) {
    const plot = `Tu lote, a ${formatNumber(elevation)} m, está`;
    const worse = 'Los datos de la zona lo representan peor.';
    if (elevation < min) return `${plot} por debajo de todas ellas. ${worse}`;
    if (elevation > max) return `${plot} por encima de todas ellas. ${worse}`;
    return `${plot} dentro de ese rango.`;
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
      `Entre ${first} y ${last}, la temperatura ha ` +
      `${degrees >= 0 ? 'subido' : 'bajado'} a un ritmo de ${rate} °C cada ` +
      `${years} años. Equivale a sembrar unos ${change} m más ` +
      `${degrees >= 0 ? 'abajo' : 'arriba'}, porque la temperatura cambia ` +
      `unos ${lapse} °C por cada 1.000 m.`
    );
  },
  notAProjection: 'Es la tendencia ya observada, no una proyección climática.',
};

export const DATA = {
  title: 'Datos',
  ownYears: 'años propios',
  /**
   * Explain the quality label.
   * @param {Quality} quality Label.
   * @return {string} A sentence.
   */
  quality(quality) {
    return QUALITY_DETAIL[quality];
  },
  flags:
    'Un año propio no está copiado, ajustado ni descartado. En la gráfica, ' +
    'los copiados y los ajustados son círculos vacíos.',
  /**
   * Explain the vertical line of the chart.
   * @param {number} year Year in which the reporting system changed.
   * @return {string} A sentence.
   */
  seriesBreak(year) {
    return (
      'La línea vertical marca el cambio del sistema de reporte en ' +
      `${year}: las dos partes no son del todo comparables.`
    );
  },
};

export const BEFORE = {
  title: 'Antes de sembrar',
  visit: 'Visita técnica',
  soil: 'Análisis de suelo',
  legal: 'Uso legal del suelo',
};

export const COMPARISON = {
  start: 'Comparar con otro municipio',
  see: 'Ver comparación',
  /**
   * Title the comparison of a crop.
   * @param {Crop} crop Crop.
   * @return {string} The title.
   */
  title(crop) {
    return `Comparar ${CROP[crop]}`;
  },
  /**
   * Title the list to add a municipality.
   * @param {Crop} crop Crop.
   * @return {string} The title.
   */
  addCrop(crop) {
    return `Agregar ${CROP[crop]}`;
  },
  add: 'Agregar municipio',
  /**
   * Invite to add municipalities.
   * @param {number} limit Highest number of municipalities.
   * @return {string} A sentence.
   */
  empty(limit) {
    return `Agrega hasta ${limit} municipios.`;
  },
  /**
   * Tell that there is no room for another municipality.
   * @param {number} limit Highest number of municipalities.
   * @return {string} Two sentences.
   */
  full(limit) {
    return `Ya hay ${limit}, que es el máximo. Quita uno para agregar otro.`;
  },
  /**
   * Describe the chart.
   * @param {Crop} crop Crop.
   * @return {string} The description.
   */
  chart(crop) {
    return (
      `Historia y predicción del rendimiento de ${CROP[crop]} en los ` +
      'municipios elegidos. ' +
      'Los datos están en «Ver tabla».'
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
    return `${first} rendiría más que ${second} en ${times} de cada 10 casos.`;
  },
  /**
   * Tell that the test does not separate two municipalities.
   * @param {string} first The one with the higher central value.
   * @param {string} second The next one.
   * @return {string} A sentence.
   */
  tied(first, second) {
    return `Entre ${first} ${chooseConjunction(second)} ${second} no hay un favorito claro.`;
  },
  /**
   * Name the municipality with less risk.
   * @param {string} name Name of the municipality.
   * @param {number} low Its lower limit.
   * @return {string} One or two sentences.
   */
  safest(name, low) {
    return (
      `Arriesga menos: ${name}. Tiene el límite bajo más alto ` +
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
      `Mayor potencial: ${name}. Tiene el límite alto más alto ` +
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
      `Arriesga menos y tiene más potencial: ${name}, con los dos límites ` +
      'más altos.'
    );
  },
  why: '¿De dónde sale?',
  /**
   * Name the button that takes a municipality out.
   * @param {string} name Name of the municipality.
   * @return {string} The label.
   */
  remove(name) {
    return `Quitar ${name}`;
  },
};

/**
 * Write a percentage with one decimal.
 * @param {number} value Percentage.
 * @return {string} Text such as "66,1 %".
 */
function formatExactPercent(value) {
  return `${formatNumber(value, 1)}\u00a0%`;
}

/** Explain the test of the comparison in past years. */
export const ODDS = {
  title: '¿Cuál rendiría más?',
  /**
   * Describe the test.
   * @param {number} years Past years of the test.
   * @return {string} A paragraph.
   */
  intro(years) {
    return (
      `Tomamos ${years} años pasados y comparamos los municipios de dos en ` +
      'dos, solo con lo que se sabía antes de cada año y sin datos copiados ' +
      'ni ajustados. Estas veces rindió ' +
      'más el que la predicción ponía arriba, según la diferencia entre sus ' +
      'valores centrales:'
    );
  },
  headers: ['Diferencia', 'Rindió más', 'Empate'],
  /**
   * Name a group of pairs by the difference between their central values.
   * @param {number} low Lower end, in %.
   * @param {number|null} high Upper end, or null in the last group.
   * @return {string} The label.
   */
  gap(low, high) {
    if (high === null) return `${low}\u00a0% o más`;
    return `${low} a ${high}\u00a0%`;
  },
  /**
   * Compare the forecast with choosing by the last yield.
   * @param {ComparisonTest} test Test of the year.
   * @return {string} A paragraph.
   */
  simpleRule({score, last_yield_score: last}) {
    return (
      `En total acertó el ${formatExactPercent(score)}, contando cada empate como ` +
      `medio acierto; al azar sería el ${formatPercent(CHANCE_PCT)}. Elegir al que ` +
      `más rindió en el último dato acertó el ${formatExactPercent(last)}.`
    );
  },
  notSupported:
    'Con estos resultados no basta para decir cuál rendirá más, así que solo ' +
    'mostramos los límites de cada uno.',
  floor:
    'Riesgo: en esos años, el del límite bajo más alto cayó por debajo de ese ' +
    'valor menos veces que el otro.',
  ceiling:
    'Potencial: el del límite alto más alto superó el límite alto del otro ' +
    'más veces que al revés.',
};

export const GUIDE = {
  level: {
    title: 'Nivel',
    text: 'Más barras, mejor rinde la zona frente al país.',
  },
  range: {
    title: 'Rango',
    text: 'Lo posible, del límite bajo al alto. Más ancho, menos certeza.',
  },
  accuracy: {
    title: 'Acierto',
    text:
      'De cada 10 predicciones de años pasados, cuántas cayeron en el ' +
      'rango.',
  },
  advice:
    'Los datos son promedios del municipio: no dicen qué pasará en tu lote ' +
    'ni recomiendan invertir.',
};

export const METHOD = {
  title: 'Método y pruebas',
  forecast:
    'Los límites los calcula un modelo de aprendizaje automático (LightGBM), ' +
    'entrenado con el historial de todos los municipios y corregido con sus ' +
    'errores de años anteriores. No predice la cosecha de tu lote, y una ' +
    'siembra nueva tarda años en producir.',
  shown: 'Mostramos el nivel de la zona.',
  notShown: 'No mostramos un nivel de la zona.',
  /**
   * Tell how often the ranges were right.
   * @param {ForecastValidation} validation Test of the forecast.
   * @return {string} A paragraph.
   */
  coverage({years}) {
    const list = years.map((test) => {
      const share = formatPercent(test.coverage_pct);
      return (
        `${test.year}, ${share} (${test.tested_years} años pasados ` +
        `probados; el peor, ${test.worst_year})`
      );
    });
    return (
      'Al predecir años pasados solo con lo que se sabía en ese momento, el ' +
      'dato real quedó entre los dos límites este porcentaje de las veces: ' +
      `${list.join('; ')}.`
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
      `Entrenamos con ${labels.old} y probamos con ${labels.new}, en ` +
      'municipios que el método no había visto. La correlación entre el ' +
      'orden previsto y el real fue ' +
      `${formatInterval(accuracy.spearman, low, high)}; 1 sería perfecto y 0, ` +
      'azar.'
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
      `De los municipios señalados como de rendimiento alto, el ${correct} ` +
      'lo fue de verdad; al azar sería el 33%. En promedio rindieron ' +
      `${high} veces la media nacional, frente a ${low} de los señalados ` +
      'como de rendimiento bajo.'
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
      'El clima del año cambió la precisión del modelo (R²) de ' +
      `${before} a ${after}, un cambio entre ${formatNumber(low, 2)} y ` +
      `${formatNumber(high, 2)}.`
    );
  },
  dataProblems:
    'Muchos municipios reportan cifras copiadas del año anterior o ajustadas ' +
    'con un mismo factor. Son problemas de los datos de origen: los ' +
    'marcamos, pero no se pueden corregir. Los datos son promedios ' +
    'municipales; dentro de un municipio hay lotes muy distintos.',
};

export const SOURCES = {
  title: 'Fuentes',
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
    return `, fecha de descarga: ${formatDate(date, LOCALE)}`;
  },
};

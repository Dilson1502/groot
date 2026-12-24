/**
 * @fileoverview Every text of the page, in Spanish, the language of its readers.
 *
 * To offer another language, copy this file, translate it and import it in `main.js` and in
 * the components.
 */

const LOCALE = 'es-CO';

/** Texts of `index.html`, by the value of their `data-text` attribute. */
export const STATIC_TEXT = {
  pageTitle: 'Zonas de café y cacao en Colombia',
  skipToResult: 'Ir al resultado',
  heading: '¿Cómo rinde esta zona?',
  intro: 'Rendimiento histórico de café y cacao por municipio en Colombia, para quien va a ' +
      'sembrar y para su técnico.',
  cropLegend: 'Cultivo',
  coffeeOption: 'Café',
  cocoaOption: 'Cacao',
  siteLabel: 'Coordenadas o municipio',
  siteHelp: 'Latitud y longitud, o el nombre del municipio. También puedes tocar el mapa.',
  elevationLabel: 'Altitud del lote en metros (opcional)',
  submit: 'Consultar',
  comparisonTitle: 'Comparar sitios',
  reliabilityTitle: '¿Qué tan fiable es?',
  adviceTitle: 'Antes de sembrar',
  advice: 'Esta página describe lo que ha pasado en la zona; no dice qué pasará en tu lote ni ' +
      'recomienda invertir. Antes de decidir, pide una visita técnica, haz un análisis de ' +
      'suelo y confirma en la alcaldía o en la autoridad ambiental el uso legal del suelo.',
  sourcesTitle: 'Fuentes',
};

/**
 * Number in the local format.
 * @param {number} value
 * @param {number=} decimals
 * @return {string}
 */
export function formatNumber(value, decimals = 0) {
  return value.toLocaleString(LOCALE, {
    minimumFractionDigits: decimals, maximumFractionDigits: decimals,
    signDisplay: 'negative',  // Avoids "-0,00".
  });
}

/**
 * Turns an uppercase name into title case.
 * @param {string} text
 * @return {string}
 */
export function titleCase(text) {
  const minor = new Set(['de', 'del', 'la', 'las', 'los', 'el', 'y']);
  return text.toLocaleLowerCase('es').split(' ').map((word, i) =>
    i && minor.has(word) ? word :
        word.replace(/^[^\p{L}]*\p{L}/u, (c) => c.toLocaleUpperCase('es'))).join(' ');
}

/**
 * @param {{name: string, department: string}} municipality
 * @return {string}
 */
export function placeName(municipality) {
  return `${titleCase(municipality.name)}, ${titleCase(municipality.department)}`;
}

const n = formatNumber;
const tons = (value) => `${n(value, 2)} t/ha`;

export const CROP = {coffee: 'café', cocoa: 'cacao'};
export const YIELD_CLASS = {low: 'bajo', medium: 'medio', high: 'alto'};
export const SUITABILITY = {
  high: 'Alta', medium: 'Media', low: 'Baja', unsuitable: 'No apta',
  excluded: 'Exclusión legal',
};
export const QUALITY = {
  good: 'buena', fair: 'regular', low: 'baja', insufficient: 'insuficiente',
};
const QUALITY_DETAIL = {
  good: 'Buena: menos de una cuarta parte de los años está copiada, ajustada o descartada.',
  fair: 'Regular: entre una cuarta parte y la mitad de los años está copiada, ajustada o ' +
      'descartada.',
  low: 'Baja: la mitad de los años o más está copiada, ajustada o descartada.',
  insufficient: 'Insuficiente: hay menos de cinco años de datos.',
};
/** Meaning of the flags that keep a value; the empty one is the usual case. */
export const RECORD_FLAG = {
  '': 'Dato propio del año',
  'copied': 'Repite el rendimiento del año anterior',
  'adjusted': 'Ajustado con el mismo factor que casi todo el país',
};
/** Reasons to discard a record. */
export const DISCARD_REASON = {
  no_harvest: 'Descartado: sin área cosechada',
  no_production: 'Descartado: sin producción',
  scale_error: 'Descartado: rendimientos multiplicados por 10 en el departamento',
  above_maximum: 'Descartado: rendimiento demasiado alto para ser real',
};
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

export const FORM = {
  emptySite: 'Escribe unas coordenadas o un municipio, o toca el mapa.',
  unknownSite: 'No encontramos ese sitio. Escribe el municipio como aparece en la lista, o ' +
      'latitud y longitud, por ejemplo 1.85, -76.05.',
  ambiguousSite: (matches) => `Hay ${matches.length} municipios con ese nombre. Agrega el ` +
      `departamento: ${matches.map(placeName).join('; ')}.`,
  invalidElevation: (max) => `La altitud debe ser un número entre 0 y ${max} metros.`,
};

/** Messages for the error codes of the API. */
const API_ERROR = {
  swapped_coordinates: ({lat, lon}) =>
    `Parece que están invertidas: primero va la latitud. Prueba con ${lat}, ${lon}.`,
  positive_longitude: ({lat, lon}) =>
    `En Colombia la longitud es negativa. Prueba con ${lat}, ${lon}.`,
  outside_colombia: () => 'Ese punto está fuera de Colombia. Escribe latitud y longitud, por ' +
      'ejemplo 1.85, -76.05.',
};

/**
 * Explains an error of the API.
 * @param {string} code
 * @param {?{lat: number, lon: number}} suggestion
 * @return {string}
 */
export function apiErrorMessage(code, suggestion) {
  return API_ERROR[code]?.(suggestion) ??
      'No se pudieron cargar los datos. Inténtalo de nuevo en un momento.';
}

export const MAP = {
  caption: (count, crop) => `Mapa de Colombia. Cada punto es uno de los ${count} municipios ` +
      `con datos de ${CROP[crop]}. Toca un lugar para consultarlo.`,
};

export const RESULT = {
  title: (crop, site) => `${titleCase(CROP[crop])} en ${site}`,
  zone: (yieldClass) => `Zona de rendimiento ${YIELD_CLASS[yieldClass]}`,
  usualRange: (count, crop, zone) => `En los ${count} municipios con ${CROP[crop]} más ` +
      `cercanos, lo habitual ha sido entre ${n(zone.low_t_ha, 2)} y ${tons(zone.high_t_ha)}. ` +
      `El promedio nacional es ${tons(zone.national_t_ha)}.`,
  periodHeaders: ['En t/ha', 'Zona', 'Promedio', 'Rango', 'País'],
  periodRow: (label, zone) => [
    label, YIELD_CLASS[zone.yield_class], n(zone.mean_t_ha, 2),
    `${n(zone.low_t_ha, 2)} a ${n(zone.high_t_ha, 2)}`, n(zone.national_t_ha, 2)],
  classChanged: (before, after, labels, changeYear) => 'La zona cambió de clase: era de ' +
      `rendimiento ${YIELD_CLASS[before]} en ${labels.old} y es ${YIELD_CLASS[after]} en ` +
      `${labels.new}. En ${changeYear} también cambió la forma de reportar los datos, así ` +
      'que el cambio puede no ser real.',
  levelNotSupported: 'La clase ordena zonas con acierto moderado. Las toneladas describen lo ' +
      'reportado por los municipios vecinos; no predicen tu cosecha.',
  tooFar: 'Sin datos cerca',
  tooFarDetail: (crop, nearest, maxKm) => `El municipio con ${CROP[crop]} más cercano es ` +
      `${placeName(nearest)}, a ${n(nearest.distance_km)} km. A más de ${maxKm} km no ` +
      'clasificamos la zona, porque nada de lo observado la representa.',
  notSupported: (crop) => `Sin predicción para ${CROP[crop]}`,
  notSupportedDetail: (crop) => 'Al probar el método con datos de años posteriores, los ' +
      `municipios vecinos no sirvieron para saber qué zonas rinden más en ${CROP[crop]}. Por ` +
      'eso no mostramos una clase. Abajo está lo que sí se conoce del municipio.',
  isSeat: (municipality) => `Cabecera de ${placeName(municipality)}.`,
  nearestSeat: (municipality) => 'La cabecera municipal más cercana es ' +
      `${placeName(municipality)}, a ${n(municipality.distance_km)} km. Si tu lote pertenece ` +
      'a otro municipio, búscalo por su nombre.',
  addToComparison: 'Agregar a la comparación',
};

export const SUITABILITY_CARD = {
  title: 'Aptitud oficial (UPRA)',
  intro: (municipality) =>
    `Parte del territorio de ${titleCase(municipality.name)} en cada clase:`,
  missing: 'La UPRA no publica aptitud para este municipio.',
  anyClass: 'Tu lote puede estar en cualquiera de esas clases. ',
  link: 'Consulta el punto exacto en el mapa de la UPRA',
};

export const ELEVATION_CARD = {
  title: 'Altitud',
  neighbors: ({min_m: min, max_m: max}) => 'Las cabeceras de los municipios vecinos están ' +
      `entre ${n(min)} y ${n(max)} m sobre el nivel del mar.`,
  site: (elevation, {min_m: min, max_m: max}) => {
    const worse = ' Los datos de la zona lo representan peor.';
    const where = elevation < min ? `por debajo de todas ellas.${worse}` :
        elevation > max ? `por encima de todas ellas.${worse}` : 'dentro de ese intervalo.';
    return `Tu lote, a ${n(elevation)} m, queda ${where}`;
  },
};

export const CLIMATE_CARD = {
  title: 'Lluvia y temperatura',
  rainfall: (municipality, total) =>
    `Llueven unos ${n(total)} mm al año en ${titleCase(municipality.name)}.`,
  warming: ({degrees_c: degrees, equivalent_m: meters, years}, metadata) =>
    `Entre ${metadata.first_climate_year} y ${metadata.last_year}, la temperatura ha ` +
      `${degrees >= 0 ? 'subido' : 'bajado'} a un ritmo de ${n(Math.abs(degrees), 1)} °C cada ` +
      `${years} años. Equivale a sembrar unos ${n(Math.abs(meters))} m más ` +
      `${degrees >= 0 ? 'abajo' : 'arriba'}, porque la temperatura cambia unos ` +
      `${n(metadata.lapse_rate_c_per_km)} °C por cada 1.000 m.`,
  notAProjection: 'Es la tendencia ya observada, no una proyección climática.',
};

export const HISTORY_CARD = {
  title: 'Historia del municipio',
  quality: 'Calidad del dato. ',
  qualityDetail: (quality) => QUALITY_DETAIL[quality],
  seriesBreak: (year) => `La línea vertical marca el cambio de sistema de reporte en ${year}: ` +
      'los dos tramos no son del todo comparables.',
  missing: (crop) => `No hay registros de ${CROP[crop]} en este municipio.`,
};

export const CHARTS = {
  showTable: 'Ver los datos en tabla',
  months: ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'],
  historyTitle: (crop, municipality) =>
    `Rendimiento de ${CROP[crop]} en ${titleCase(municipality.name)}, t/ha`,
  historyHeaders: ['Año', 't/ha', 'Hectáreas', 'Calidad'],
  historyDetail: (record) =>
    `${record.year}: ${tons(record.yield_t_ha)}. ${RECORD_FLAG[record.flag]}.`,
  noValue: 'sin dato',
  rainfallTitle: 'Lluvia media de cada mes, en milímetros',
  rainfallHeaders: ['Mes', 'mm'],
};

export const COMPARISON = {
  empty: 'Consulta un sitio y usa «Agregar a la comparación» para verlo aquí.',
  duplicate: 'Ese sitio ya está en la comparación.',
  full: (limit) =>
    `Solo se pueden comparar ${limit} sitios a la vez. Quita uno para agregar otro.`,
  added: (count, limit) => `Agregado. Llevas ${count} de ${limit}.`,
  removed: 'Sitio quitado.',
  remove: 'Quitar',
  removeLabel: (site) => `Quitar ${site} de la comparación`,
  tooFar: 'sin datos cerca',
  notSupported: 'sin predicción',
  notEnoughData: 'datos insuficientes',
  missing: 'sin dato',
  zone: (zone) => `${YIELD_CLASS[zone.yield_class]} (${tons(zone.mean_t_ha)})`,
  suitability: 'Aptitud alta o media',
  rainfall: 'Lluvia al año',
  rainfallValue: (total) => `${n(total)} mm`,
  temperature: 'Temperatura',
  temperatureValue: ({degrees_c: degrees, years}) =>
    `${degrees >= 0 ? '+' : ''}${n(degrees, 1)} °C cada ${years} años`,
  quality: 'Calidad del dato',
};

const interval = (value, low, high) =>
  `${n(value, 2)} (intervalo del 95 %: ${n(low, 2)} a ${n(high, 2)})`;

export const RELIABILITY = {
  shown: 'Mostramos la clase de zona. ',
  notShown: 'No mostramos una clase de zona. ',
  ranking: (accuracy, labels) => `Entrenamos con ${labels.old} y comprobamos en ` +
      `${labels.new}, con municipios que el método no había visto. La relación entre el orden ` +
      'previsto y el real fue ' +
      `${interval(accuracy.spearman, accuracy.spearman_ci_low, accuracy.spearman_ci_high)}; ` +
      '1 sería perfecto y 0, azar.',
  terciles: (accuracy) => 'De los municipios señalados como altos, ' +
      `${n(accuracy.pct_high_correct)} % lo fueron de verdad; al azar serían 33 %. Rindieron ` +
      `en promedio ${n(accuracy.high_tercile, 2)} veces el promedio nacional, frente a ` +
      `${n(accuracy.low_tercile, 2)} los señalados como bajos.`,
  climate: (c) => 'El clima del año cambió el acierto del modelo (R²) de ' +
      `${n(c.r2_without, 2)} a ${n(c.r2_with, 2)}, con un cambio entre ${n(c.ci_low, 2)} y ` +
      `${n(c.ci_high, 2)}.`,
  dataProblems: 'Muchos municipios reportan cifras copiadas del año anterior o ajustadas con ' +
      'un mismo factor. Son problemas de los datos de origen: los marcamos, pero no se pueden ' +
      'corregir. Los datos son promedios municipales; dentro de un municipio hay lotes muy ' +
      'distintos.',
};

export const SOURCES = {
  name: (id) => SOURCE[id] ?? id,
  downloadedOn: (date) => `, descargado el ${date.split('-').reverse().join('/')}`,
};

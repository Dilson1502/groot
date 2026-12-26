/**
 * @fileoverview Every text of the page, in Spanish, the language of most of its
 * readers. It has the same exports as `en.js`.
 */

import {formatDate, numberFormatter, placeName, titleCase} from './format.js';

/**
 * @import {
 *   Accuracy, Contribution, Crop, ElevationRange, ForecastValidation, ForecastYear, Metadata, NearbyMunicipality,
 *   Period, PeriodZone, Place, Point, Quality, SuitabilityClass, Warming,
 *   YieldClass, YieldForecast,
 * } from '../types.js'
 */

const LOCALE = 'es-CO';

/**
 * Texts of `index.html`, by the value of their `data-text` attribute.
 * @type {Record<string, string>}
 */
export const STATIC_TEXT = {
  pageTitle: 'Zonas de café y cacao en Colombia',
  skipToResult: 'Ir al resultado',
  heading: '¿Cómo rinde esta zona?',
  intro:
    'Rendimiento histórico de café y cacao por municipio en Colombia, y su ' +
    'predicción para los próximos años, para quien va a sembrar y su técnico.',
  cropLegend: 'Cultivo',
  coffeeOption: 'Café',
  cocoaOption: 'Cacao',
  departmentLabel: 'Departamento',
  departmentPlaceholder: 'Elige un departamento',
  municipalityLabel: 'Municipio',
  municipalityPlaceholder: 'Elige un municipio',
  siteHelp: 'También puedes tocar el mapa.',
  exactLocationLegend: 'Ubicación exacta (opcional)',
  coordinatesLabel: 'Latitud y longitud',
  elevationLabel: 'Altitud en metros',
  submit: 'Consultar',
  comparisonTitle: 'Comparar sitios',
  reliabilityTitle: '¿Qué tan confiable es?',
  adviceTitle: 'Antes de sembrar',
  advice:
    'Esta página describe lo que ha pasado en la zona y da un rango posible ' +
    'para el próximo año en el municipio. No dice qué pasará en tu lote ni ' +
    'recomienda invertir. Antes de decidir, pide una visita ' +
    'técnica, haz un análisis de suelo y confirma el uso legal del suelo en ' +
    'la alcaldía o con la autoridad ambiental.',
  sourcesTitle: 'Fuentes',
};

/** Writes a number, with the decimals that are asked for. */
export const formatNumber = numberFormatter(LOCALE);

/**
 * Writes a yield with its unit.
 * @param {number} value Yield.
 * @return {string} Text such as "1,05 t/ha".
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
  return `${formatNumber(low, 2)} a ${formatNumber(high, 2)}`;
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
  return `${middle} (intervalo del 95%: ${start} a ${end})`;
}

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
  good: 'buena',
  fair: 'regular',
  low: 'baja',
  insufficient: 'insuficiente',
};

/** @type {Record<Quality, string>} */
const QUALITY_DETAIL = {
  good:
    'Buena: menos de una cuarta parte de los años tiene datos copiados, ' +
    'ajustados o descartados.',
  fair:
    'Regular: entre una cuarta parte y la mitad de los años tiene datos ' +
    'copiados, ajustados o descartados.',
  low:
    'Baja: la mitad de los años o más tiene datos copiados, ajustados o ' +
    'descartados.',
  insufficient: 'Insuficiente: hay menos de cinco años de datos.',
};

/**
 * Meaning of the flags that keep a value; the empty one is the usual case.
 * @type {Record<string, string>}
 */
export const RECORD_FLAG = {
  '': 'Dato propio del año',
  'copied': 'Repite el rendimiento del año anterior',
  'adjusted': 'Ajustado con el mismo factor que casi todo el país',
};

/**
 * Reasons to discard a record.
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

export const FORM = {
  emptySite: 'Elige un municipio, escribe unas coordenadas o toca el mapa.',
  invalidCoordinates:
    'No pudimos leer las coordenadas. Escribe latitud y longitud, por ' +
    'ejemplo 1.85, -76.05.',
  /**
   * Tells what the default location is and where it comes from.
   * @param {Place} municipality Chosen municipality.
   * @param {boolean} withElevation Whether the elevation is the default too.
   * @return {string} A paragraph.
   */
  defaultLocation(municipality, withElevation) {
    const elevation = withElevation
      ? ' La altitud es de SRTM, a través de OpenTopoData.'
      : '';
    return (
      'Por defecto usamos la cabecera municipal de ' +
      `${placeName(municipality)}, que es su casco urbano y no tu lote. Las ` +
      `coordenadas son de DIVIPOLA, del DANE.${elevation} Si conoces las de ` +
      'tu lote, escríbelas aquí.'
    );
  },
  /**
   * Explains the valid elevations.
   * @param {number} max Highest elevation.
   * @return {string} The message.
   */
  invalidElevation(max) {
    return (
      'La altitud debe ser un número entre 0 y ' +
      `${formatNumber(max)} metros.`
    );
  },
};

const OUTSIDE_COLOMBIA =
  'Ese punto está fuera de Colombia. Escribe latitud y longitud, por ' +
  'ejemplo 1.85, -76.05.';
const UNAVAILABLE =
  'No se pudieron cargar los datos. Inténtalo de nuevo en un momento.';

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
    return `Parecen invertidas: primero va la latitud. Prueba con ${point}.`;
  }
  if (code === 'positive_longitude') {
    return `En Colombia la longitud es negativa. Prueba con ${point}.`;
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
      `Mapa de Colombia. Cada punto es uno de los ${count} municipios con ` +
      `datos de ${CROP[crop]}. Toca un lugar para consultarlo.`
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
    return `${titleCase(CROP[crop])} en ${site}`;
  },
  /**
   * Names the class of a zone.
   * @param {YieldClass} yieldClass Class.
   * @return {string} The verdict.
   */
  zone(yieldClass) {
    return `Zona de rendimiento ${YIELD_CLASS[yieldClass]}`;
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
      `En los ${count} municipios con ${CROP[crop]} más cercanos, el ` +
      `rendimiento habitual ha estado entre ${low} y ` +
      `${tons(zone.high_t_ha)}. El promedio nacional es ` +
      `${tons(zone.national_t_ha)}.`
    );
  },
  periodHeaders: ['En t/ha', 'Nivel', 'Promedio', 'Rango', 'País'],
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
      range.map((v) => formatNumber(v, 2)).join(' a '),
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
      'La zona cambió de clase: su rendimiento era ' +
      `${YIELD_CLASS[before]} en ${labels.old} y es ${YIELD_CLASS[after]} en ` +
      `${labels.new}. En ${changeYear} también cambió la forma de reportar ` +
      'los datos, así que el cambio puede no ser real.'
    );
  },
  levelNotSupported:
    'La clase ordena las zonas con una precisión moderada. Las toneladas ' +
    'describen lo que reportaron los municipios vecinos; no predicen tu ' +
    'cosecha.',
  tooFar: 'Sin datos cerca',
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
      `El municipio con ${CROP[crop]} más cercano es ` +
      `${placeName(nearest)}, a ${distance} km. A más de ${maxKm} km no ` +
      'clasificamos la zona, porque nada de lo observado la representa.'
    );
  },
  /**
   * Titles a crop without classes.
   * @param {Crop} crop Crop.
   * @return {string} The verdict.
   */
  notSupported(crop) {
    return `Sin clase de zona para ${CROP[crop]}`;
  },
  /**
   * Explains why a crop has no classes.
   * @param {Crop} crop Crop.
   * @return {string} A paragraph.
   */
  notSupportedDetail(crop) {
    return (
      'Al probar el método con datos de años posteriores, los municipios ' +
      'vecinos no sirvieron para saber qué zonas rinden más en ' +
      `${CROP[crop]}. Por eso no mostramos una clase. Abajo está lo que sí ` +
      'se conoce del municipio.'
    );
  },
  /**
   * Tells that the site is a municipal seat.
   * @param {Place} municipality Municipality.
   * @return {string} A sentence.
   */
  isSeat(municipality) {
    return `Cabecera municipal de ${placeName(municipality)}.`;
  },
  /**
   * Tells which municipal seat is the nearest.
   * @param {NearbyMunicipality} municipality Municipality.
   * @return {string} A paragraph.
   */
  nearestSeat(municipality) {
    const distance = formatNumber(municipality.distance_km);
    return (
      `La cabecera municipal más cercana es ${placeName(municipality)}, a ` +
      `${distance} km. Si tu lote pertenece a otro municipio, elígelo en ` +
      'la lista.'
    );
  },
  addToComparison: 'Agregar a la comparación',
};

export const SUITABILITY_CARD = {
  title: 'Aptitud oficial (UPRA)',
  /**
   * Introduces the classes.
   * @param {Place} municipality Municipality.
   * @return {string} A sentence.
   */
  intro(municipality) {
    return `Parte del territorio de ${titleCase(municipality.name)} en cada clase:`;
  },
  missing: 'La UPRA no publica la aptitud de este municipio.',
  anyClass: 'Tu lote puede estar en cualquiera de esas clases. ',
  link: 'Consulta el punto exacto en el mapa de la UPRA',
};

export const ELEVATION_CARD = {
  title: 'Altitud',
  /**
   * Describes the elevation of the neighbors.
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
   * Compares the plot with the neighbors.
   * @param {number} elevation Elevation of the plot.
   * @param {ElevationRange} range Lowest and highest elevation.
   * @return {string} One or two sentences.
   */
  site(elevation, {min_m: min, max_m: max}) {
    const plot = `Tu lote, a ${formatNumber(elevation)} m, está`;
    const worse = 'Los datos de la zona lo representan peor.';
    if (elevation < min) return `${plot} por debajo de todas ellas. ${worse}`;
    if (elevation > max) return `${plot} por encima de todas ellas. ${worse}`;
    return `${plot} dentro de ese rango.`;
  },
};

export const CLIMATE_CARD = {
  title: 'Lluvia y temperatura',
  /**
   * Describes the yearly rainfall.
   * @param {Place} municipality Municipality.
   * @param {number} total Millimeters.
   * @return {string} A sentence.
   */
  rainfall(municipality, total) {
    const name = titleCase(municipality.name);
    return `Llueven unos ${formatNumber(total)} mm al año en ${name}.`;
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
      `Entre ${first} y ${last}, la temperatura ha ` +
      `${degrees >= 0 ? 'subido' : 'bajado'} a un ritmo de ${rate} °C cada ` +
      `${years} años. Equivale a sembrar unos ${change} m más ` +
      `${degrees >= 0 ? 'abajo' : 'arriba'}, porque la temperatura cambia ` +
      `unos ${lapse} °C por cada 1.000 m.`
    );
  },
  notAProjection: 'Es la tendencia ya observada, no una proyección climática.',
};

export const HISTORY_CARD = {
  title: 'Historia y predicción del municipio',
  quality: 'Calidad de los datos. ',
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
      'La línea vertical marca el cambio del sistema de reporte en ' +
      `${year}: las dos partes no son del todo comparables.`
    );
  },
  /**
   * Tells that there is no history.
   * @param {Crop} crop Crop.
   * @return {string} A sentence.
   */
  missing(crop) {
    return `No hay registros de ${CROP[crop]} en este municipio.`;
  },
};

export const FORECAST = {
  /**
   * Writes the wide range.
   * @param {YieldForecast} forecast Forecast of a year.
   * @return {string} Both limits.
   */
  range({year, low_t_ha: low, high_t_ha: high}) {
    return `${year}: entre ${formatNumber(low, 2)} y ${tons(high)}`;
  },
  headers: ['Año', 'Límites', 'Centro', 'Acierto', 'Peor año'],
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
      `Es la predicción para el promedio de ${titleCase(municipality.name)}. ` +
      `El valor central es ${tons(forecast.yield_t_ha)}, y la banda interior ` +
      `va de ${low} a ${tons(forecast.inner_high_t_ha)}.`
    );
  },
  reliability: '¿Cuánto acierta? ',
  /**
   * Tells how often the ranges were right.
   * @param {ForecastValidation} validation Test of the forecast.
   * @return {string} A paragraph.
   */
  coverage({years}) {
    const list = years.map((test) => {
      const share = formatNumber(test.coverage_pct);
      return (
        `${test.year}, ${share}% (${test.tested_years} años pasados ` +
        `probados; el peor, ${test.worst_year})`
      );
    });
    return (
      'Al predecir años pasados solo con lo que se sabía en ese momento, el ' +
      'dato real quedó entre los dos límites este porcentaje de las veces: ' +
      `${list.join('; ')}.`
    );
  },
  yearsAhead:
    'El porcentaje se mantiene parecido porque, en promedio, los límites se ' +
    'abren con cada año, no porque se sepa más. No mostramos más años porque no pasaron ' +
    'nuestra prueba con datos pasados.',
  /**
   * Compares the central value with repeating the previous year.
   * @param {ForecastValidation} validation Test of the forecast.
   * @return {string} A sentence.
   */
  againstPreviousYear({ci_low: low}) {
    return low > 0
      ? 'El valor central acierta más que repetir el dato del año anterior.'
      : 'No está demostrado que el valor central acierte más que repetir el ' +
          'dato del año anterior: fíjate en los límites, no en un solo número.';
  },
  method:
    'Los límites los calcula un modelo de aprendizaje automático (LightGBM), ' +
    'entrenado con el historial de todos los municipios y corregido con sus ' +
    'errores de años anteriores. No predice la cosecha de tu lote, y una ' +
    'siembra nueva tarda años en producir.',
  copied:
    'El último dato repite el del año anterior. Si los límites están muy ' +
    'juntos, puede ser por los datos copiados y no por más certeza.',
  /**
   * Tells that the municipality has no forecast.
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

export const CHARTS = {
  showTable: 'Ver los datos en una tabla',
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
   * Titles the history.
   * @param {Crop} crop Crop.
   * @param {Place} municipality Municipality.
   * @return {string} The title.
   */
  historyTitle(crop, municipality) {
    const name = titleCase(municipality.name);
    return `Rendimiento de ${CROP[crop]} en ${name}, t/ha`;
  },
  forecastBands: ['Límites de la predicción', 'Banda interior'],
  forecastFlag: 'Predicción',
  historyHeaders: ['Año', 't/ha', 'Hectáreas', 'Calidad'],
  /**
   * Describes a year.
   * @param {{year: number, yield_t_ha: number, flag: string}} record Record.
   * @return {string} Yield and quality.
   */
  historyDetail({year, yield_t_ha: value, flag}) {
    return `${year}: ${tons(value)}. ${RECORD_FLAG[flag]}.`;
  },
  noValue: 'sin dato',
  rainfallTitle: 'Lluvia promedio de cada mes, en milímetros',
  rainfallHeaders: ['Mes', 'mm'],
};

export const COMPARISON = {
  chartTitle: 'Rendimiento y predicción de los sitios, t/ha',
  chartNote:
    'Cada línea es el promedio del municipio. La zona de color va entre los ' +
    'límites de la predicción y la línea punteada es su valor central. Si dos ' +
    'zonas se cruzan, no se sabe cuál municipio rendirá más.',
  year: 'Año',
  /**
   * Names the forecast of a year.
   * @param {number} year Predicted year.
   * @return {string} The label.
   */
  forecast(year) {
    return `Predicción ${year}`;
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
    return `${formatRange(low, high)} t/ha (acierta el ${share}%)`;
  },
  empty: 'Consulta un sitio y usa «Agregar a la comparación» para verlo aquí.',
  duplicate: 'Ese sitio ya está en la comparación.',
  /**
   * Explains the limit.
   * @param {number} limit Highest number of sites.
   * @return {string} The message.
   */
  full(limit) {
    return (
      `Solo se pueden comparar ${limit} sitios a la vez. Quita uno para ` +
      'agregar otro.'
    );
  },
  /**
   * Confirms that a site was added.
   * @param {number} count Sites in the list.
   * @param {number} limit Highest number of sites.
   * @return {string} The message.
   */
  added(count, limit) {
    return `Agregado. Llevas ${count} de ${limit}.`;
  },
  removed: 'Sitio quitado.',
  remove: 'Quitar',
  /**
   * Names the button for screen readers.
   * @param {string} site Name of the site.
   * @return {string} The label.
   */
  removeLabel(site) {
    return `Quitar ${site} de la comparación`;
  },
  tooFar: 'sin datos cerca',
  notSupported: 'sin clase',
  notEnoughData: 'datos insuficientes',
  missing: 'sin dato',
  /**
   * Summarizes a zone.
   * @param {PeriodZone} zone Yields of the neighbors.
   * @return {string} Class and mean yield.
   */
  zone({yield_class: yieldClass, mean_t_ha: mean}) {
    return `${YIELD_CLASS[yieldClass]} (${tons(mean)})`;
  },
  suitability: 'Aptitud alta o media',
  rainfall: 'Lluvia al año',
  /**
   * Writes the rainfall.
   * @param {number} total Millimeters.
   * @return {string} The value with its unit.
   */
  rainfallValue(total) {
    return `${formatNumber(total)} mm`;
  },
  temperature: 'Temperatura',
  /**
   * Writes the warming.
   * @param {Warming} warming Trend.
   * @return {string} Degrees and period.
   */
  temperatureValue({degrees_c: degrees, years}) {
    const sign = degrees >= 0 ? '+' : '';
    return `${sign}${formatNumber(degrees, 1)} °C cada ${years} años`;
  },
  quality: 'Calidad de los datos',
};

export const RELIABILITY = {
  shown: 'Mostramos la clase de la zona. ',
  notShown: 'No mostramos una clase para la zona. ',
  /**
   * Describes how well the method ranks zones.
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
      `${interval(accuracy.spearman, low, high)}; 1 sería perfecto y 0, ` +
      'azar.'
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
      `De los municipios señalados como de rendimiento alto, el ${correct}% ` +
      'lo fue de verdad; al azar sería el 33%. En promedio rindieron ' +
      `${high} veces la media nacional, frente a ${low} de los señalados ` +
      'como de rendimiento bajo.'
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
    return `, fecha de descarga: ${formatDate(date, LOCALE)}`;
  },
};

/**
 * @fileoverview Resume lo que pasó alrededor de un sitio. Sin acceso al DOM.
 */

import {distanciaKm} from './geo.js';

/** @const {!Array<string>} */
export const PERIODOS = ['viejo', 'nuevo'];

/**
 * Años que abarca cada periodo, según los datos cargados.
 * @param {!Object} meta
 * @return {!Object<string, string>}
 */
export function nombrePeriodos(meta) {
  return {
    viejo: `${meta.anioInicial}-${meta.ultimoAnioSerieVieja}`,
    nuevo: `${meta.ultimoAnioSerieVieja + 1}-${meta.anioFinal}`,
  };
}

/** @enum {string} */
export const Estado = {
  CON_ZONA: 'con zona',
  SIN_RESPALDO: 'sin respaldo',
  LEJOS: 'lejos',
};

/**
 * Cuantil con interpolación lineal.
 * @param {!Array<number>} valores
 * @param {number} q Entre 0 y 1.
 * @return {number}
 */
export function cuantil(valores, q) {
  const orden = [...valores].sort((a, b) => a - b);
  const pos = (orden.length - 1) * q;
  const base = Math.floor(pos);
  const siguiente = orden[Math.min(base + 1, orden.length - 1)];
  return orden[base] + (siguiente - orden[base]) * (pos - base);
}

/**
 * Municipios ordenados por distancia al punto.
 * @param {{lat: number, lon: number}} punto
 * @param {!Array<!Object>} municipios
 * @return {!Array<{municipio: !Object, km: number}>}
 */
export function porDistancia(punto, municipios) {
  return municipios
      .map((municipio) => ({municipio, km: distanciaKm(punto, municipio)}))
      .sort((a, b) => a.km - b.km || a.municipio.cod.localeCompare(b.municipio.cod));
}

/**
 * Clase de una zona según los cortes de los tercios.
 * @param {number} valor
 * @param {!Array<number>} cortes
 * @return {string}
 */
export function clasificar(valor, cortes) {
  if (valor <= cortes[0]) return 'bajo';
  return valor <= cortes[1] ? 'medio' : 'alto';
}

/** Resume el rendimiento relativo de los vecinos en un periodo. */
function resumirPeriodo(cercanos, cultivo, periodo, meta) {
  const datos = meta.cultivos[cultivo];
  const valores = cercanos
      .map(({municipio}) => municipio.cultivos[cultivo]?.relativo[periodo])
      .filter((v) => v !== undefined)
      .slice(0, meta.vecinos);
  if (valores.length < meta.vecinos) return null;
  const relativo = valores.reduce((a, b) => a + b, 0) / valores.length;
  const nacional = datos.nacional[periodo];
  return {
    relativo,
    clase: clasificar(relativo, datos.cortes[periodo]),
    media: relativo * nacional,
    rango: [cuantil(valores, 0.1) * nacional, cuantil(valores, 0.9) * nacional],
    nacional,
  };
}

/**
 * Analiza un sitio para un cultivo.
 * @param {{lat: number, lon: number, alt: (number|null|undefined)}} sitio
 * @param {string} cultivo CAFE o CACAO.
 * @param {!Array<!Object>} municipios
 * @param {!Object} meta
 * @return {!Object} Estado, municipio más cercano, vecinos y resumen por periodo.
 */
export function analizar(sitio, cultivo, municipios, meta) {
  const todos = porDistancia(sitio, municipios);
  const conCultivo = todos.filter(
      ({municipio}) => municipio.cultivos[cultivo]?.historia.some((f) => f[1] !== null));
  const resultado = {
    sitio, cultivo,
    municipio: todos[0].municipio,
    kmMunicipio: todos[0].km,
    kmCultivo: conCultivo[0].km,
    municipioCultivo: conCultivo[0].municipio,
    vecinos: conCultivo.slice(0, meta.vecinos),
    zona: null,
  };
  if (resultado.kmCultivo > meta.radioKm) return {...resultado, estado: Estado.LEJOS};
  if (!meta.cultivos[cultivo].respaldada) return {...resultado, estado: Estado.SIN_RESPALDO};
  const zona = {};
  for (const periodo of [...PERIODOS, 'todo']) {
    zona[periodo] = resumirPeriodo(conCultivo, cultivo, periodo, meta);
  }
  return {...resultado, estado: Estado.CON_ZONA, zona};
}

/**
 * Pasa una tendencia de temperatura a grados y metros de altitud equivalentes.
 * @param {number} porDecada °C por década.
 * @param {!Object} meta
 * @return {{grados: number, metros: number}}
 */
export function equivalenciaTermica(porDecada, meta) {
  const grados = porDecada * meta.aniosTendencia / 10;
  return {grados, metros: Math.round(grados / meta.gradosPorKm * 1000 / 10) * 10};
}

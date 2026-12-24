/**
 * @fileoverview Cálculos geográficos y lectura de coordenadas. Sin acceso al DOM.
 */

const RADIO_TIERRA_KM = 6371;

/** Margen fuera del contorno, que es simplificado, para sitios de costa o frontera. */
const MARGEN_CONTORNO_KM = 10;

/**
 * Distancia ortodrómica entre dos puntos.
 * @param {{lat: number, lon: number}} a
 * @param {{lat: number, lon: number}} b
 * @return {number} Kilómetros.
 */
export function distanciaKm(a, b) {
  const rad = Math.PI / 180;
  const dLat = (b.lat - a.lat) * rad;
  const dLon = (b.lon - a.lon) * rad;
  const h = Math.sin(dLat / 2) ** 2 +
      Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin(dLon / 2) ** 2;
  return 2 * RADIO_TIERRA_KM * Math.asin(Math.sqrt(h));
}

/**
 * Indica si un punto está dentro de un conjunto de anillos (regla par-impar).
 * @param {{lat: number, lon: number}} punto
 * @param {!Array<!Array<!Array<number>>>} anillos Anillos de pares [lon, lat].
 * @return {boolean}
 */
export function dentroDe(punto, anillos) {
  let dentro = false;
  for (const anillo of anillos) {
    for (let i = 0, j = anillo.length - 1; i < anillo.length; j = i++) {
      const [xi, yi] = anillo[i];
      const [xj, yj] = anillo[j];
      const cruza = (yi > punto.lat) !== (yj > punto.lat) &&
          punto.lon < (xj - xi) * (punto.lat - yi) / (yj - yi) + xi;
      if (cruza) dentro = !dentro;
    }
  }
  return dentro;
}

/**
 * Indica si un punto está en Colombia, con margen cerca de una cabecera.
 * @param {{lat: number, lon: number}} punto
 * @param {!Array<!Array<!Array<number>>>} contorno
 * @param {!Array<{lat: number, lon: number}>} municipios
 * @return {boolean}
 */
export function enColombia(punto, contorno, municipios) {
  return dentroDe(punto, contorno) ||
      municipios.some((m) => distanciaKm(punto, m) <= MARGEN_CONTORNO_KM);
}

/**
 * Lee «latitud, longitud». Acepta punto o coma decimal.
 * @param {string} texto
 * @return {?{lat: number, lon: number}} Nulo si el texto no son dos números.
 */
export function leerCoordenadas(texto) {
  const numero = '[+-]?\\d{1,3}(?:[.,]\\d+)?';
  const patron = new RegExp(`^\\s*(${numero})\\s*°?\\s*(?:[,;]\\s*|\\s+)(${numero})\\s*°?\\s*$`);
  const hallado = texto.match(patron);
  if (!hallado) return null;
  const [lat, lon] = hallado.slice(1).map((v) => Number(v.replace(',', '.')));
  return {lat, lon};
}

/**
 * Explica por qué un punto no sirve, o devuelve texto vacío si sirve.
 * @param {{lat: number, lon: number}} punto
 * @param {function({lat: number, lon: number}): boolean} esValido
 * @return {string}
 */
export function motivoRechazo(punto, esValido) {
  if (esValido(punto)) return '';
  const invertido = {lat: punto.lon, lon: punto.lat};
  if (esValido(invertido)) {
    return `Parece que están invertidas: primero va la latitud. Prueba con ` +
        `${invertido.lat}, ${invertido.lon}.`;
  }
  const oeste = {lat: punto.lat, lon: -punto.lon};
  if (esValido(oeste)) {
    return `En Colombia la longitud es negativa. Prueba con ${oeste.lat}, ${oeste.lon}.`;
  }
  return 'Ese punto está fuera de Colombia. Escribe latitud y longitud, por ejemplo 1.85, -76.05.';
}

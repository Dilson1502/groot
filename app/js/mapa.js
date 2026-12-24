/**
 * @fileoverview Mapa SVG de Colombia: contorno, municipios con el cultivo y sitio elegido.
 */

import {s} from './dom.js';

const ANCHO = 360;
const LIMITES = {oeste: -79.3, este: -66.6, sur: -4.4, norte: 12.7};
/** A esta latitud media, un grado de longitud mide casi lo mismo que uno de latitud. */
const ESCALA = ANCHO / (LIMITES.este - LIMITES.oeste);
const ALTO = Math.round((LIMITES.norte - LIMITES.sur) * ESCALA);

/** Dibuja el mapa y avisa del punto que se toca. */
export class Mapa {
  /**
   * @param {!SVGElement} svg
   * @param {!Array<!Array<!Array<number>>>} contorno
   * @param {function({lat: number, lon: number})} alElegir
   */
  constructor(svg, contorno, alElegir) {
    this.svg_ = svg;
    this.puntos_ = s('g', {class: 'puntos'});
    this.marca_ = s('g', {class: 'marca'});
    svg.setAttribute('viewBox', `0 0 ${ANCHO} ${ALTO}`);
    svg.append(s('path', {class: 'pais', d: trazado(contorno)}), this.puntos_, this.marca_);
    svg.addEventListener('click', (evento) => alElegir(this.aCoordenadas_(evento)));
  }

  /** @param {!Array<!Object>} municipios Municipios con el cultivo elegido. */
  mostrarMunicipios(municipios) {
    this.puntos_.replaceChildren(...municipios.map((m) => {
      const [x, y] = proyectar(m.lon, m.lat);
      return s('circle', {cx: x, cy: y, r: 1.6});
    }));
  }

  /** @param {{lat: number, lon: number}} sitio */
  marcar(sitio) {
    const [x, y] = proyectar(sitio.lon, sitio.lat);
    this.marca_.replaceChildren(s('circle', {cx: x, cy: y, r: 7}),
        s('circle', {cx: x, cy: y, r: 2.5, class: 'centro'}));
  }

  /** @private */
  aCoordenadas_(evento) {
    const caja = this.svg_.getBoundingClientRect();
    const escala = Math.min(caja.width / ANCHO, caja.height / ALTO);
    const x = (evento.clientX - caja.left - (caja.width - ANCHO * escala) / 2) / escala;
    const y = (evento.clientY - caja.top - (caja.height - ALTO * escala) / 2) / escala;
    return {
      lat: Number((LIMITES.norte - y / ESCALA).toFixed(3)),
      lon: Number((x / ESCALA + LIMITES.oeste).toFixed(3)),
    };
  }
}

/** Pasa longitud y latitud a unidades del SVG. */
function proyectar(lon, lat) {
  return [(lon - LIMITES.oeste) * ESCALA, (LIMITES.norte - lat) * ESCALA]
      .map((v) => Number(v.toFixed(1)));
}

/** Une los anillos en un solo trazado. */
function trazado(anillos) {
  return anillos.map((anillo) => 'M' +
      anillo.map(([lon, lat]) => proyectar(lon, lat).join(' ')).join('L') + 'Z').join('');
}

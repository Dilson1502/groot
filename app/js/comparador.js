/**
 * @fileoverview Lista de hasta cuatro sitios, guardada en el navegador.
 */

/** @const {number} */
export const LIMITE = 4;

const CLAVE = 'sitios-comparados-v1';

/** Guarda los sitios que se comparan. */
export class Comparador {
  /** @param {?Storage} almacen Almacenamiento del navegador, o nulo si no hay. */
  constructor(almacen) {
    this.almacen_ = almacen;
    this.sitios_ = this.leer_();
  }

  /** @return {!Array<!Object>} Copia de la lista. */
  get sitios() {
    return [...this.sitios_];
  }

  /**
   * Agrega un sitio.
   * @param {{lat: number, lon: number, nombre: string, cultivo: string}} sitio
   * @return {string} Mensaje para la persona.
   */
  agregar(sitio) {
    if (this.sitios_.some((s) => idDe(s) === idDe(sitio))) {
      return 'Ese sitio ya está en la comparación.';
    }
    if (this.sitios_.length >= LIMITE) {
      return `Solo se pueden comparar ${LIMITE} sitios a la vez. Quita uno para agregar otro.`;
    }
    this.sitios_.push(sitio);
    this.guardar_();
    return `Agregado. Llevas ${this.sitios_.length} de ${LIMITE}.`;
  }

  /** @param {string} id Identificador de `idDe`. */
  quitar(id) {
    this.sitios_ = this.sitios_.filter((s) => idDe(s) !== id);
    this.guardar_();
  }

  /** @private */
  leer_() {
    try {
      const lista = JSON.parse(this.almacen_?.getItem(CLAVE) ?? '[]');
      const valida = Array.isArray(lista) ? lista : [];
      return valida.filter((s) => Number.isFinite(s?.lat) && Number.isFinite(s?.lon) &&
          ['CAFE', 'CACAO'].includes(s.cultivo)).slice(0, LIMITE);
    } catch {
      return [];  // Un dato dañado no debe impedir que la página cargue.
    }
  }

  /** @private */
  guardar_() {
    try {
      this.almacen_?.setItem(CLAVE, JSON.stringify(this.sitios_));
    } catch {
      // Sin espacio o en modo privado, la lista dura lo que dure la página.
    }
  }
}

/**
 * Identifica un sitio por cultivo y coordenadas.
 * @param {!Object} sitio
 * @return {string}
 */
export function idDe(sitio) {
  return `${sitio.cultivo}:${sitio.lat.toFixed(4)},${sitio.lon.toFixed(4)}`;
}

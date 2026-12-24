/**
 * @fileoverview Une los datos, el formulario, el mapa y las vistas.
 */

import {Comparador} from './comparador.js';
import {h} from './dom.js';
import {analizar} from './estimacion.js';
import {enColombia, leerCoordenadas, motivoRechazo} from './geo.js';
import {Mapa} from './mapa.js';
import {
  titular, vistaComparador, vistaFiabilidad, vistaFuentes, vistaResultado,
} from './vistas.js';

const ALTITUD_MAXIMA = 5800;
const porId = (id) => document.getElementById(id);

/** Descarga un JSON del propio sitio. */
async function leerJson(ruta) {
  const respuesta = await fetch(ruta);
  if (!respuesta.ok) throw new Error(`${ruta}: ${respuesta.status}`);
  return respuesta.json();
}

/** Texto sin tildes ni mayúsculas, para buscar municipios. */
function simplificar(texto) {
  return texto.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase()
      .replace(/[^a-z0-9]+/g, ' ').trim();
}

/** Coordina la página. */
class Aplicacion {
  constructor(municipios, meta) {
    this.municipios_ = municipios;
    this.meta_ = meta;
    this.formulario_ = porId('formulario');
    this.sitio_ = null;
    this.comparador_ = new Comparador(almacen());
    this.mapa_ = new Mapa(porId('mapa'), meta.contorno, (punto) => this.elegirPunto_(punto));
    this.porNombre_ = new Map();
    for (const m of municipios) {
      const completo = `${titular(m.nombre)}, ${titular(m.dep)}`;
      for (const clave of [simplificar(completo), simplificar(m.nombre)]) {
        this.porNombre_.set(clave, [...(this.porNombre_.get(clave) ?? []), m]);
      }
    }
  }

  /** Conecta los eventos y dibuja el estado inicial. */
  iniciar() {
    porId('lista-municipios').append(...this.municipios_.map(
        (m) => h('option', {value: `${titular(m.nombre)}, ${titular(m.dep)}`})));
    porId('fiabilidad').append(...vistaFiabilidad(this.meta_));
    porId('fuentes').append(...vistaFuentes(this.meta_.fuentes));
    this.formulario_.addEventListener('submit', (evento) => {
      evento.preventDefault();
      this.consultar_(true);
    });
    for (const radio of this.formulario_.cultivo) {
      radio.addEventListener('change', () => {
        this.dibujarMunicipios_();
        if (this.sitio_) this.consultar_(false);
      });
    }
    this.dibujarMunicipios_();
    this.dibujarComparador_();
  }

  get cultivo_() {
    return this.formulario_.cultivo.value;
  }

  /** @private */
  elegirPunto_({lat, lon}) {
    this.formulario_.sitio.value = `${lat}, ${lon}`;
    this.consultar_(false);
  }

  /** @private */
  consultar_(moverFoco) {
    const {sitio, error} = this.leerSitio_();
    porId('aviso').textContent = error;
    this.formulario_.sitio.setAttribute('aria-invalid', String(Boolean(error)));
    if (error) {
      this.sitio_ = null;
      porId('resultado').replaceChildren();
      return;
    }
    this.sitio_ = sitio;
    this.mapa_.marcar(sitio);
    const analisis = analizar(sitio, this.cultivo_, this.municipios_, this.meta_);
    const resultado = porId('resultado');
    resultado.replaceChildren(...vistaResultado(analisis, this.meta_, () => this.comparar_()));
    if (moverFoco) {
      resultado.focus({preventScroll: true});
      resultado.scrollIntoView({block: 'start'});
    }
  }

  /** @private */
  leerSitio_() {
    const altitud = this.leerAltitud_();
    if (altitud.error) return altitud;
    const texto = this.formulario_.sitio.value.trim();
    if (!texto) return {error: 'Escribe unas coordenadas o un municipio, o toca el mapa.'};
    const punto = leerCoordenadas(texto);
    if (punto) {
      const error = motivoRechazo(
          punto, (p) => enColombia(p, this.meta_.contorno, this.municipios_));
      return {error, sitio: {...punto, alt: altitud.valor, nombre: `${punto.lat}, ${punto.lon}`}};
    }
    const hallados = this.porNombre_.get(simplificar(texto)) ?? [];
    if (hallados.length === 1) {
      const [m] = hallados;
      return {error: '', sitio: {lat: m.lat, lon: m.lon, alt: altitud.valor,
        nombre: `${titular(m.nombre)}, ${titular(m.dep)}`}};
    }
    if (hallados.length > 1) {
      return {error: `Hay ${hallados.length} municipios con ese nombre. Agrega el departamento: ` +
          hallados.map((m) => `${titular(m.nombre)}, ${titular(m.dep)}`).join('; ') + '.'};
    }
    return {error: 'No encontramos ese sitio. Escribe el municipio como aparece en la lista, o ' +
        'latitud y longitud, por ejemplo 1.85, -76.05.'};
  }

  /** @private */
  leerAltitud_() {
    const texto = this.formulario_.altitud.value.trim();
    if (!texto) return {valor: null};
    // «1.500» y «1500» son la misma altitud: aquí el punto separa miles.
    const valor = Number(texto.replace(/\s*m$/i, '').replace(/[.\s](?=\d{3}$)/, ''));
    if (!Number.isFinite(valor) || valor < 0 || valor > ALTITUD_MAXIMA) {
      return {error: `La altitud debe ser un número entre 0 y ${ALTITUD_MAXIMA} metros.`};
    }
    return {valor};
  }

  /** @private */
  comparar_() {
    porId('aviso-comparador').textContent =
        this.comparador_.agregar({...this.sitio_, cultivo: this.cultivo_});
    this.dibujarComparador_();
    porId('titulo-comparador').scrollIntoView({block: 'start'});
  }

  /** @private */
  dibujarComparador_() {
    const analisis = this.comparador_.sitios.map((sitio) => ({
      ...analizar(sitio, sitio.cultivo, this.municipios_, this.meta_), sitio}));
    porId('comparador').replaceChildren(vistaComparador(analisis, this.meta_, (id) => {
      this.comparador_.quitar(id);
      porId('aviso-comparador').textContent = 'Sitio quitado.';
      this.dibujarComparador_();
    }));
  }

  /** @private */
  dibujarMunicipios_() {
    const conCultivo = this.municipios_.filter(
        (m) => m.cultivos[this.cultivo_]?.historia.some((f) => f[1] !== null));
    this.mapa_.mostrarMunicipios(conCultivo);
    porId('pie-mapa').textContent = `Mapa de Colombia. Cada punto es uno de los ` +
        `${conCultivo.length} municipios con datos de ` +
        `${this.cultivo_ === 'CAFE' ? 'café' : 'cacao'}. Toca un lugar para consultarlo.`;
  }
}

/** Almacenamiento local, o nulo si el navegador lo bloquea. */
function almacen() {
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

try {
  const [municipios, meta] = await Promise.all([leerJson('municipios.json'), leerJson('meta.json')]);
  new Aplicacion(municipios, meta).iniciar();
} catch (error) {
  porId('aviso').textContent =
      'No se pudieron cargar los datos. Recarga la página o vuelve a correr el análisis.';
  throw error;
}

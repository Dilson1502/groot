/**
 * @fileoverview Construye las secciones de la página a partir del análisis.
 */

import {h, numero} from './dom.js';
import {idDe} from './comparador.js';
import {equivalenciaTermica, Estado, nombrePeriodos, PERIODOS} from './estimacion.js';
import {graficoHistoria, graficoLluvia, tabla} from './graficos.js';

const NOMBRE_CULTIVO = {CAFE: 'café', CACAO: 'cacao'};
const CLASES_APTITUD = [
  ['alta', 'Alta'], ['media', 'Media'], ['baja', 'Baja'], ['no_apta', 'No apta'],
  ['exclusion', 'Exclusión legal'],
];
const CALIDAD = {
  buena: 'Buena: menos de una cuarta parte de los años está copiada, ajustada o descartada.',
  regular: 'Regular: entre una cuarta parte y la mitad de los años está copiada, ajustada o ' +
      'descartada.',
  baja: 'Baja: la mitad de los años o más está copiada, ajustada o descartada.',
  insuficiente: 'Insuficiente: hay menos de cinco años de datos.',
};
const URL_UPRA = 'https://sipra.upra.gov.co/nacional';

const toneladas = (v) => `${numero(v, 2)} t/ha`;
const lugar = (m) => `${titular(m.nombre)}, ${titular(m.dep)}`;

/** Pasa un nombre en mayúsculas a mayúscula inicial. */
export function titular(texto) {
  const menores = new Set(['de', 'del', 'la', 'las', 'los', 'el', 'y']);
  return texto.toLocaleLowerCase('es').split(' ').map((p, i) =>
    i && menores.has(p) ? p : p.replace(/^[^\p{L}]*\p{L}/u, (c) => c.toLocaleUpperCase('es')))
      .join(' ');
}

/** Veredicto de un sitio con zona clasificada. */
function veredictoConZona(analisis, meta) {
  const {zona, cultivo} = analisis;
  const [viejo, nuevo] = PERIODOS.map((p) => zona[p]);
  const partes = [
    h('p', {class: `clase clase-${zona.todo.clase}`},
        h('span', {class: 'pastilla', 'aria-hidden': 'true'}),
        `Zona de rendimiento ${zona.todo.clase}`),
    h('p', {}, `En los ${meta.vecinos} municipios con ${NOMBRE_CULTIVO[cultivo]} más cercanos, ` +
        `lo habitual ha sido entre ${numero(zona.todo.rango[0], 2)} y ` +
        `${toneladas(zona.todo.rango[1])}. El promedio nacional es ` +
        `${toneladas(zona.todo.nacional)}.`),
    h('div', {class: 'tabla-ancha tabla-justa'}, tabla(
        ['En t/ha', 'Zona', 'Promedio', 'Rango', 'País'],
        PERIODOS.filter((p) => zona[p]).map((p) => [
          nombrePeriodos(meta)[p], zona[p].clase, numero(zona[p].media, 2),
          `${numero(zona[p].rango[0], 2)} a ${numero(zona[p].rango[1], 2)}`,
          numero(zona[p].nacional, 2)]))),
  ];
  if (viejo && nuevo && viejo.clase !== nuevo.clase) {
    partes.push(h('p', {class: 'nota'}, `La zona cambió de clase: era de rendimiento ` +
        `${viejo.clase} en ${nombrePeriodos(meta).viejo} y es ${nuevo.clase} en ` +
        `${nombrePeriodos(meta).nuevo}. En ${meta.ultimoAnioSerieVieja + 1} también cambió ` +
        'la forma de reportar los datos, así que el cambio puede no ser real.'));
  }
  if (!meta.cultivos[cultivo].nivelRespaldado) {
    partes.push(h('p', {class: 'nota'}, 'La clase ordena zonas con acierto moderado. Las ' +
        'toneladas describen lo reportado por los municipios vecinos; no predicen tu cosecha.'));
  }
  return partes;
}

/** Veredicto cuando no se puede clasificar. */
function veredictoSinZona(analisis, meta) {
  const nombre = NOMBRE_CULTIVO[analisis.cultivo];
  if (analisis.estado === Estado.LEJOS) {
    return [
      h('p', {class: 'clase'}, 'Sin datos cerca'),
      h('p', {}, `El municipio con ${nombre} más cercano es ${lugar(analisis.municipioCultivo)}, ` +
          `a ${numero(analisis.kmCultivo)} km. A más de ${meta.radioKm} km no clasificamos la ` +
          'zona, porque nada de lo observado la representa.'),
    ];
  }
  return [
    h('p', {class: 'clase'}, `Sin predicción para ${nombre}`),
    h('p', {}, `Al probar el método con datos de años posteriores, los municipios vecinos no ` +
        `sirvieron para saber qué zonas rinden más en ${nombre}. Por eso no mostramos una ` +
        'clase. Abajo está lo que sí se conoce del municipio.'),
  ];
}

/** Aptitud oficial del municipio. */
function seccionAptitud(municipio, cultivo) {
  const aptitud = municipio.cultivos[cultivo]?.aptitud;
  return h('section', {class: 'tarjeta'}, h('h3', {}, 'Aptitud oficial (UPRA)'),
      aptitud ? [
        h('p', {}, `Parte del territorio de ${titular(municipio.nombre)} en cada clase:`),
        h('ul', {class: 'aptitud'}, CLASES_APTITUD.map(([clave, texto]) => h('li', {},
            h('span', {}, texto),
            h('span', {class: 'pista', 'aria-hidden': 'true'},
                h('span', {class: 'relleno', style: `width:${aptitud[clave]}%`})),
            h('strong', {}, `${numero(aptitud[clave], 1)} %`)))),
      ] : h('p', {}, 'La UPRA no publica aptitud para este municipio.'),
      h('p', {}, 'Tu lote puede estar en cualquiera de esas clases. ',
          h('a', {href: URL_UPRA, target: '_blank', rel: 'noopener'},
              'Consulta el punto exacto en el mapa de la UPRA'), '.'));
}

/** Altitud del sitio y de los municipios vecinos. */
function seccionAltitud(analisis) {
  const alturas = analisis.vecinos.map(({municipio}) => municipio.alt).filter((a) => a !== null);
  const [minima, maxima] = [Math.min(...alturas), Math.max(...alturas)];
  const {alt} = analisis.sitio;
  const partes = [h('p', {}, `Las cabeceras de los municipios vecinos están entre ` +
      `${numero(minima)} y ${numero(maxima)} m sobre el nivel del mar.`)];
  if (Number.isFinite(alt)) {
    const donde = alt < minima ? 'por debajo de todas ellas' :
        alt > maxima ? 'por encima de todas ellas' : 'dentro de ese intervalo';
    partes.push(h('p', {}, `Tu lote, a ${numero(alt)} m, queda ${donde}.` +
        (donde.startsWith('dentro') ? '' : ' Los datos de la zona lo representan peor.')));
  }
  return h('section', {class: 'tarjeta'}, h('h3', {}, 'Altitud'), partes);
}

/** Lluvia y tendencia de temperatura. */
function seccionClima(municipio, meta) {
  const partes = [];
  if (municipio.lluvia) {
    const total = municipio.lluvia.reduce((a, b) => a + b, 0);
    partes.push(h('p', {}, `Llueven unos ${numero(Math.round(total / 10) * 10)} mm al año en ` +
        `${titular(municipio.nombre)}.`), graficoLluvia(municipio.lluvia));
  }
  const {grados, metros} = equivalenciaTermica(municipio.cambioTemp, meta);
  const sentido = grados >= 0 ? 'subido' : 'bajado';
  partes.push(h('p', {}, `Entre ${meta.anioInicialClima} y ${meta.anioFinal}, la temperatura ha ` +
      `${sentido} a un ritmo de ${numero(Math.abs(grados), 1)} °C cada ${meta.aniosTendencia} ` +
      `años. Equivale a sembrar unos ${numero(Math.abs(metros))} m más ` +
      `${grados >= 0 ? 'abajo' : 'arriba'}, porque la temperatura cambia unos ` +
      `${numero(meta.gradosPorKm)} °C por cada 1.000 m.`),
  h('p', {class: 'nota'}, 'Es la tendencia ya observada, no una proyección climática.'));
  return h('section', {class: 'tarjeta'}, h('h3', {}, 'Lluvia y temperatura'), partes);
}

/** Historia anual y calidad del dato. */
function seccionHistoria(municipio, cultivo, meta) {
  const datos = municipio.cultivos[cultivo];
  const hayDatos = datos?.historia.some((f) => f[1] !== null);
  const titulo = `Rendimiento de ${NOMBRE_CULTIVO[cultivo]} en ${titular(municipio.nombre)}, t/ha`;
  return h('section', {class: 'tarjeta tarjeta-ancha'}, h('h3', {}, 'Historia del municipio'),
      hayDatos ? [
        h('p', {}, h('strong', {}, 'Calidad del dato. '), CALIDAD[datos.calidad]),
        graficoHistoria(datos.historia, titulo, meta),
        h('p', {class: 'nota'}, 'La línea vertical marca el cambio de sistema de reporte en ' +
            '2019: los dos tramos no son del todo comparables.'),
      ] : h('p', {}, `No hay registros de ${NOMBRE_CULTIVO[cultivo]} en este municipio.`));
}

/**
 * Resultado completo de un sitio.
 * @param {!Object} analisis Resultado de `analizar`.
 * @param {!Object} meta
 * @param {function()} alComparar
 * @return {!Array<!Node>}
 */
export function vistaResultado(analisis, meta, alComparar) {
  const {municipio, kmMunicipio, cultivo, sitio, estado} = analisis;
  const conZona = estado === Estado.CON_ZONA;
  const referencia = kmMunicipio < 0.5 ? `Cabecera de ${lugar(municipio)}.` :
      `La cabecera municipal más cercana es ${lugar(municipio)}, a ${numero(kmMunicipio)} km. ` +
      'Si tu lote pertenece a otro municipio, búscalo por su nombre.';
  return [
    h('div', {class: 'veredicto'},
        h('h2', {}, `${titular(NOMBRE_CULTIVO[cultivo])} en ${sitio.nombre}`),
        conZona ? veredictoConZona(analisis, meta) : veredictoSinZona(analisis, meta),
        h('p', {class: 'ayuda'}, referencia),
        h('button', {type: 'button', onclick: alComparar}, 'Agregar a la comparación')),
    h('div', {class: 'tarjetas'}, seccionAptitud(municipio, cultivo),
        estado === Estado.LEJOS ? null : seccionAltitud(analisis),
        seccionClima(municipio, meta), seccionHistoria(municipio, cultivo, meta)),
  ];
}

/** Texto de la zona de un sitio en el comparador. */
function textoZona(analisis, periodo) {
  if (analisis.estado === Estado.LEJOS) return 'sin datos cerca';
  if (analisis.estado === Estado.SIN_RESPALDO) return 'sin predicción';
  const zona = analisis.zona[periodo];
  return zona ? `${zona.clase} (${toneladas(zona.media)})` : 'datos insuficientes';
}

/**
 * Tabla del comparador.
 * @param {!Array<!Object>} analisis Uno por sitio.
 * @param {!Object} meta
 * @param {function(string)} alQuitar
 * @return {!Node}
 */
export function vistaComparador(analisis, meta, alQuitar) {
  if (!analisis.length) {
    return h('p', {}, 'Consulta un sitio y usa «Agregar a la comparación» para verlo aquí.');
  }
  return h('ul', {class: 'sitios'}, analisis.map((a) => {
    const termica = equivalenciaTermica(a.municipio.cambioTemp, meta);
    const aptitud = a.municipio.cultivos[a.cultivo]?.aptitud;
    const lluvia = a.municipio.lluvia?.reduce((x, y) => x + y, 0);
    const datos = [
      [nombrePeriodos(meta).viejo, textoZona(a, 'viejo')],
      [nombrePeriodos(meta).nuevo, textoZona(a, 'nuevo')],
      ['Aptitud alta o media', aptitud ? `${numero(aptitud.alta + aptitud.media)} %` : 'sin dato'],
      ['Lluvia al año', lluvia ? `${numero(Math.round(lluvia / 10) * 10)} mm` : 'sin dato'],
      ['Temperatura', `${termica.grados >= 0 ? '+' : ''}${numero(termica.grados, 1)} °C ` +
          `cada ${meta.aniosTendencia} años`],
      ['Calidad del dato', a.municipio.cultivos[a.cultivo]?.calidad ?? 'sin dato'],
    ];
    return h('li', {class: 'tarjeta'},
        h('h3', {}, `${titular(NOMBRE_CULTIVO[a.cultivo])} en ${a.sitio.nombre}`),
        h('dl', {}, datos.map(([k, v]) => h('div', {}, h('dt', {}, k), h('dd', {}, v)))),
        h('button', {type: 'button', onclick: () => alQuitar(idDe(a.sitio)),
          'aria-label': `Quitar ${a.sitio.nombre} de la comparación`}, 'Quitar'));
  }));
}

/**
 * Resultados de la validación en palabras.
 * @param {!Object} meta
 * @return {!Array<!Node>}
 */
export function vistaFiabilidad(meta) {
  const intervalo = (o, clave) =>
    `${numero(o[clave], 2)} (intervalo del 95 %: ${numero(o[`${clave}_ic_inf`], 2)} a ` +
    `${numero(o[`${clave}_ic_sup`], 2)})`;
  const cultivos = Object.entries(meta.cultivos).map(([clave, c]) => {
    const nombre = NOMBRE_CULTIVO[clave];
    const m = c.municipio;
    return h('section', {class: 'tarjeta'}, h('h3', {}, titular(nombre)),
        h('p', {}, h('strong', {}, c.respaldada ? 'Mostramos la clase de zona. ' :
            'No mostramos una clase de zona. '),
        `Entrenamos con ${nombrePeriodos(meta).viejo} y comprobamos en ` +
        `${nombrePeriodos(meta).nuevo}, con municipios que el método no ` +
        `había visto. La relación entre el orden previsto y el real fue ${intervalo(m, 'spearman')}; ` +
        '1 sería perfecto y 0, azar.'),
        h('p', {}, `De los municipios señalados como altos, ${numero(m.pct_alto_acertado)} % lo ` +
            'fueron de verdad; al azar serían 33 %. Rindieron en promedio ' +
            `${numero(m.tercio_alto, 2)} veces el promedio nacional, frente a ` +
            `${numero(m.tercio_bajo, 2)} los señalados como bajos.`),
        h('p', {}, `El clima del año cambió el acierto del modelo (R²) de ` +
            `${numero(c.clima.R2_sin, 2)} a ${numero(c.clima.R2_con, 2)}, con un cambio entre ` +
            `${numero(c.clima.ic_inf, 2)} y ${numero(c.clima.ic_sup, 2)}.`));
  });
  return [
    h('div', {class: 'tarjetas'}, cultivos),
    h('p', {}, 'Muchos municipios reportan cifras copiadas del año anterior o ajustadas con un ' +
        'mismo factor. Son problemas de los datos de origen: los marcamos, pero no se pueden ' +
        'corregir. Los datos son promedios municipales; dentro de un municipio hay lotes muy ' +
        'distintos.'),
  ];
}

/**
 * Lista de fuentes con fecha.
 * @param {!Array<{nombre: string, url: string, fecha: string}>} fuentes
 * @return {!Array<!Node>}
 */
export function vistaFuentes(fuentes) {
  return fuentes.map((f) => h('li', {},
      h('a', {href: f.url, target: '_blank', rel: 'noopener'}, f.nombre),
      `, descargado el ${f.fecha.split('-').reverse().join('/')}`));
}

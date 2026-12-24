/**
 * @fileoverview Gráficos SVG pequeños. Cada uno lleva su tabla equivalente.
 */

import {h, numero, s} from './dom.js';

const MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];

/** @const {!Object<string, string>} */
export const NOMBRE_MARCA = {
  '': 'Dato propio del año',
  'copiado': 'Repite el rendimiento del año anterior',
  'ajustado': 'Ajustado con el mismo factor que casi todo el país',
};

/** Envuelve un gráfico con título, texto emergente y tabla. */
function figura(titulo, svg, leyenda, encabezados, filas) {
  const detalle = h('p', {class: 'detalle', 'aria-hidden': 'true'}, ' ');
  for (const zona of svg.querySelectorAll('[data-detalle]')) {
    zona.addEventListener('pointerenter', () => {
      detalle.textContent = zona.dataset.detalle;
    });
  }
  svg.addEventListener('pointerleave', () => {
    detalle.textContent = ' ';
  });
  return h('figure', {class: 'grafico'},
      h('figcaption', {}, titulo), svg, detalle, leyenda,
      h('details', {}, h('summary', {}, 'Ver los datos en tabla'),
          h('div', {class: 'tabla-ancha'}, tabla(encabezados, filas))));
}

/**
 * Tabla con encabezados.
 * @param {!Array<string>} encabezados
 * @param {!Array<!Array<string>>} filas La primera celda es el encabezado de la fila.
 * @return {!HTMLElement}
 */
export function tabla(encabezados, filas) {
  return h('table', {},
      h('thead', {}, h('tr', {}, encabezados.map((e) => h('th', {scope: 'col'}, e)))),
      h('tbody', {}, filas.map(([primera, ...resto]) => h('tr', {},
          h('th', {scope: 'row'}, primera), resto.map((c) => h('td', {}, c))))));
}

/** Redondea hacia arriba a un tope cómodo para el eje. */
function tope(valor, paso) {
  return Math.max(paso, Math.ceil(valor / paso) * paso);
}

/** Líneas horizontales y rótulos del eje vertical. */
function ejeVertical(maximo, paso, y, x0, x1, decimales) {
  const nodos = [];
  for (let v = 0; v <= maximo + 1e-9; v += paso) {
    nodos.push(s('line', {class: 'rejilla', x1: x0, x2: x1, y1: y(v), y2: y(v)}),
        s('text', {class: 'eje', x: x0 - 6, y: y(v) + 4, 'text-anchor': 'end'},
            numero(v, decimales)));
  }
  return nodos;
}

/** Punto de la historia: la forma indica la calidad del dato, no solo el color. */
function marcaHistoria(x, y, marca) {
  if (marca === 'copiado') return s('circle', {class: 'hueco', cx: x, cy: y, r: 4});
  if (marca === 'ajustado') {
    return s('rect', {class: 'hueco', x: x - 4, y: y - 4, width: 8, height: 8});
  }
  return s('circle', {class: 'lleno', cx: x, cy: y, r: 4});
}

/**
 * Historia anual del rendimiento de un municipio.
 * @param {!Array<!Array>} historia Filas [año, t/ha o nulo, hectáreas, marca].
 * @param {string} titulo
 * @param {!Object} meta Años que abarcan los datos.
 * @return {!HTMLElement}
 */
export function graficoHistoria(historia, titulo, meta) {
  const [ancho, alto, x0, x1, y0, y1] = [340, 180, 34, 332, 10, 154];
  const {anioInicial: inicio, anioFinal: fin, ultimoAnioSerieVieja: corteAnio} = meta;
  const conDato = historia.filter((f) => f[1] !== null);
  const maximo = tope(Math.max(...conDato.map((f) => f[1])), 0.5);
  const x = (anio) => x0 + 8 + (anio - inicio) / (fin - inicio) * (x1 - x0 - 16);
  const y = (v) => y1 - v / maximo * (y1 - y0);
  const tramos = conDato.map((f, i) => {
    const seguido = i > 0 && conDato[i - 1][0] === f[0] - 1 && f[0] !== corteAnio + 1;
    return `${seguido ? 'L' : 'M'}${x(f[0]).toFixed(1)} ${y(f[1]).toFixed(1)}`;
  }).join('');
  const corte = (x(corteAnio) + x(corteAnio + 1)) / 2;
  const svg = s('svg', {viewBox: `0 0 ${ancho} ${alto}`, role: 'img', 'aria-label': titulo},
      ejeVertical(maximo, maximo > 2 ? 1 : 0.5, y, x0, x1, 1),
      s('line', {class: 'corte', x1: corte, x2: corte, y1: y0, y2: y1}),
      [inicio, (inicio + corteAnio + 1) / 2, corteAnio + 1, fin].map((a) => s('text',
          {class: 'eje', x: x(a), y: y1 + 18, 'text-anchor': 'middle'}, String(a))),
      s('path', {class: 'linea', d: tramos}),
      conDato.map((f) => marcaHistoria(x(f[0]), y(f[1]), f[3])),
      conDato.map((f) => s('rect', {
        'class': 'zona', 'x': x(f[0]) - 8, 'y': y0, 'width': 16, 'height': y1 - y0,
        'data-detalle': `${f[0]}: ${numero(f[1], 2)} t/ha. ${NOMBRE_MARCA[f[3]]}.`,
      })));
  const leyenda = h('ul', {class: 'leyenda'}, Object.entries(NOMBRE_MARCA).map(([clave, texto]) =>
    h('li', {}, s('svg', {viewBox: '0 0 12 12', class: 'muestra', 'aria-hidden': 'true'},
        marcaHistoria(6, 6, clave)), texto)));
  const filas = historia.map((f) => [String(f[0]), f[1] === null ? 'sin dato' : numero(f[1], 2),
    f[2] === null ? '' : numero(f[2]), NOMBRE_MARCA[f[3]] ?? `Descartado: ${f[3]}`]);
  return figura(titulo, svg, leyenda, ['Año', 't/ha', 'Hectáreas', 'Calidad'], filas);
}

/**
 * Lluvia media de cada mes.
 * @param {!Array<number>} lluvia Doce valores en milímetros.
 * @return {!HTMLElement}
 */
export function graficoLluvia(lluvia) {
  const [ancho, alto, x0, x1, y0, y1] = [340, 150, 34, 332, 10, 124];
  const paso = Math.max(...lluvia) > 400 ? 200 : 100;
  const maximo = tope(Math.max(...lluvia), paso);
  const y = (v) => y1 - v / maximo * (y1 - y0);
  const celda = (x1 - x0) / 12;
  const titulo = 'Lluvia media de cada mes, en milímetros';
  const svg = s('svg', {viewBox: `0 0 ${ancho} ${alto}`, role: 'img', 'aria-label': titulo},
      ejeVertical(maximo, paso, y, x0, x1, 0),
      lluvia.map((v, i) => s('path', {class: 'barra', d: barra(
          x0 + i * celda + 3, y(v), celda - 6, y1)})),
      MESES.map((m, i) => s('text', {class: 'eje', x: x0 + (i + 0.5) * celda, y: y1 + 16,
        'text-anchor': 'middle'}, m[0].toUpperCase())),
      lluvia.map((v, i) => s('rect', {'class': 'zona', 'x': x0 + i * celda, 'y': y0,
        'width': celda, 'height': y1 - y0, 'data-detalle': `${MESES[i]}: ${numero(v)} mm`})));
  return figura(titulo, svg, null, ['Mes', 'mm'], lluvia.map((v, i) => [MESES[i], numero(v)]));
}

/** Barra con las esquinas superiores redondeadas. */
function barra(x, y, ancho, base) {
  const r = Math.min(4, base - y, ancho / 2);
  return `M${x} ${base}V${y + r}Q${x} ${y} ${x + r} ${y}H${x + ancho - r}` +
      `Q${x + ancho} ${y} ${x + ancho} ${y + r}V${base}Z`;
}

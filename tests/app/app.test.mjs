/** @fileoverview Pruebas de la lógica de la app: node --test tests/app/app.test.mjs */

import assert from 'node:assert/strict';
import {test} from 'node:test';

import {Comparador, idDe, LIMITE} from '../../app/js/comparador.js';
import {analizar, clasificar, cuantil, equivalenciaTermica, Estado} from
  '../../app/js/estimacion.js';
import {dentroDe, distanciaKm, leerCoordenadas, motivoRechazo} from '../../app/js/geo.js';

const CUADRADO = [[[-80, -5], [-66, -5], [-66, 13], [-80, 13], [-80, -5]]];
const esValido = (p) => dentroDe(p, CUADRADO);

/** Diez municipios en fila hacia el norte, con rendimientos relativos crecientes. */
function municipios() {
  return Array.from({length: 10}, (_, i) => ({
    cod: `0500${i}`, nombre: `M${i}`, dep: 'X', lat: 5 + i * 0.05, lon: -75, alt: 1500,
    cultivos: {CAFE: {historia: [[2020, 1, 10, '']],
      relativo: {viejo: 0.8, nuevo: 1.2, todo: 0.5 + i * 0.1}}},
  }));
}

const META = {
  vecinos: 10, radioKm: 30, gradosPorKm: 6, aniosTendencia: 25,
  cultivos: {CAFE: {respaldada: true, nacional: {viejo: 1, nuevo: 1.1, todo: 1},
    cortes: {viejo: [0.9, 1], nuevo: [0.9, 1], todo: [0.9, 1]}}},
};

test('lee coordenadas con punto o coma decimal', () => {
  assert.deepEqual(leerCoordenadas('1.85, -76.05'), {lat: 1.85, lon: -76.05});
  assert.deepEqual(leerCoordenadas('1,85; -76,05'), {lat: 1.85, lon: -76.05});
  assert.deepEqual(leerCoordenadas(' 1.85 -76.05 '), {lat: 1.85, lon: -76.05});
  assert.equal(leerCoordenadas('Pitalito'), null);
});

test('explica las coordenadas invertidas y el signo de la longitud', () => {
  assert.equal(motivoRechazo({lat: 1.85, lon: -76.05}, esValido), '');
  assert.match(motivoRechazo({lat: -76.05, lon: 1.85}, esValido), /invertidas.*1\.85, -76\.05/);
  assert.match(motivoRechazo({lat: 1.85, lon: 76.05}, esValido), /negativa/);
  assert.match(motivoRechazo({lat: 48, lon: 2}, esValido), /fuera de Colombia/);
});

test('distancia entre Bogotá y Medellín', () => {
  const km = distanciaKm({lat: 4.61, lon: -74.08}, {lat: 6.25, lon: -75.56});
  assert.ok(Math.abs(km - 245) < 5);
});

test('cuantil interpola y clasificar respeta los cortes', () => {
  assert.equal(cuantil([3, 1, 2], 0.5), 2);
  assert.equal(cuantil([0, 10], 0.1), 1);
  assert.deepEqual([0.9, 0.95, 1.1].map((v) => clasificar(v, [0.9, 1])),
      ['bajo', 'medio', 'alto']);
});

test('clasifica una zona y detecta el cambio de clase entre periodos', () => {
  const {estado, zona} = analizar({lat: 5.2, lon: -75}, 'CAFE', municipios(), META);
  assert.equal(estado, Estado.CON_ZONA);
  assert.equal(zona.todo.clase, 'medio');
  assert.equal(zona.viejo.clase, 'bajo');
  assert.equal(zona.nuevo.clase, 'alto');
  assert.ok(Math.abs(zona.nuevo.media - 1.32) < 1e-9);
});

test('no clasifica a más de 30 km ni sin respaldo de la validación', () => {
  assert.equal(analizar({lat: 0, lon: -70}, 'CAFE', municipios(), META).estado, Estado.LEJOS);
  const sinRespaldo = structuredClone(META);
  sinRespaldo.cultivos.CAFE.respaldada = false;
  const r = analizar({lat: 5.2, lon: -75}, 'CAFE', municipios(), sinRespaldo);
  assert.equal(r.estado, Estado.SIN_RESPALDO);
  assert.equal(r.zona, null);
});

test('la tendencia se traduce a metros con 6 °C por kilómetro', () => {
  const {grados, metros} = equivalenciaTermica(0.24, META);
  assert.ok(Math.abs(grados - 0.6) < 1e-9);
  assert.equal(metros, 100);
});

test('el comparador guarda, no repite y explica el límite', () => {
  const datos = new Map();
  const almacen = {getItem: (k) => datos.get(k) ?? null, setItem: (k, v) => datos.set(k, v)};
  const comparador = new Comparador(almacen);
  const sitio = (i) => ({lat: i, lon: -75, nombre: String(i), cultivo: 'CAFE'});
  for (let i = 0; i < LIMITE; i++) comparador.agregar(sitio(i));
  assert.match(comparador.agregar(sitio(0)), /ya está/);
  assert.match(comparador.agregar(sitio(9)), /Solo se pueden comparar 4/);
  assert.equal(new Comparador(almacen).sitios.length, LIMITE);
  comparador.quitar(idDe(sitio(0)));
  assert.equal(new Comparador(almacen).sitios.length, LIMITE - 1);
});

test('un almacenamiento dañado no rompe la página', () => {
  const almacen = {getItem: () => '{mal', setItem: () => {
    throw new Error('lleno');
  }};
  const comparador = new Comparador(almacen);
  assert.deepEqual(comparador.sitios, []);
  comparador.agregar({lat: 1, lon: -75, nombre: 'a', cultivo: 'CACAO'});
  assert.equal(comparador.sitios.length, 1);
});

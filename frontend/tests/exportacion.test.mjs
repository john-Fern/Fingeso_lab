import test from 'node:test';
import assert from 'node:assert/strict';
import { nombreDesdeContentDisposition } from '../src/utils/descarga.ts';
import { cambiosCatalogo, seleccionValida } from '../src/utils/catalogo.ts';

// LAB6 · EX-U13 · RF-12. Nombre de la planilla a partir del encabezado Content-Disposition.
// Particiones: forma simple, con comillas, extendida (RFC 6266), ausente, vacía e intentos de ruta.
const RESPALDO = 'cubicacion-7.xlsx';
const casos = [
  ['attachment; filename="cubicacion-7-casa-sencilla.xlsx"', 'cubicacion-7-casa-sencilla.xlsx'],
  ['attachment; filename=cubicacion-7.xlsx', 'cubicacion-7.xlsx'],
  ["attachment; filename=\"plano.xlsx\"; filename*=UTF-8''Cubicaci%C3%B3n%20%C3%91u%C3%B1oa.xlsx", 'Cubicación Ñuñoa.xlsx'],
  ["attachment; filename*=UTF-8''%E0%A4%A.xlsx; filename=\"respaldo.xlsx\"", 'respaldo.xlsx'],
  ['attachment; filename="../../windows/system32/x.xlsx"', 'x.xlsx'],
  ['attachment; filename="..\\..\\x.xlsx"', 'x.xlsx'],
  ['attachment; filename="a<b>c:d|e?.xlsx"', 'abcde.xlsx'],
  ['attachment; filename=""', RESPALDO],
  ['attachment', RESPALDO],
  ['', RESPALDO],
  [null, RESPALDO],
  [undefined, RESPALDO],
];
for (const [encabezado, esperado] of casos) {
  test(`EX-U13 · ${JSON.stringify(encabezado)}`, () => {
    assert.equal(nombreDesdeContentDisposition(encabezado, RESPALDO), esperado);
  });
}

// LAB6 · EX-U14 · RF-13. Reglas de la Pantalla 05, iguales a las del backend.
test('EX-U14 · selección válida: al menos una categoría conocida', () => {
  for (const valida of [['luminaria'], ['enchufe', 'interruptor'], ['luminaria', 'enchufe', 'interruptor']]) {
    assert.equal(seleccionValida(valida), true, JSON.stringify(valida));
  }
  for (const invalida of [[], ['mueble'], ['Luminaria'], ['luminaria', 'mueble'], ['']]) {
    assert.equal(seleccionValida(invalida), false, JSON.stringify(invalida));
  }
});

test('EX-U14 · hay cambios solo si el conjunto es distinto', () => {
  assert.equal(cambiosCatalogo(['luminaria', 'enchufe'], ['enchufe', 'luminaria']), false);
  assert.equal(cambiosCatalogo(['luminaria'], ['luminaria', 'luminaria']), false);
  assert.equal(cambiosCatalogo(['luminaria', 'enchufe'], ['luminaria']), true);
  assert.equal(cambiosCatalogo(['luminaria'], ['enchufe']), true);
  assert.equal(cambiosCatalogo([], []), false);
});

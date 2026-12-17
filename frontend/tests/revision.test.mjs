import test from 'node:test';
import assert from 'node:assert/strict';
import { encuadre, puntoEnPlano } from '../src/utils/visor.ts';

// LAB6 · RV-U10 · RF-10. El clic se convierte con la misma transformación de los marcadores.
// Valores límite: bordes de la imagen (válidos) y un poco fuera (se ignoran).
for (const ancho of [375, 1440]) {
  for (const [w, h] of [[640, 640], [1920, 1080], [400, 1600]]) {
    test(`RV-U10 · ida y vuelta ${w}×${h} en ${ancho}px`, () => {
      const area = { ancho, alto: 510 };
      for (const zoom of [1, 2, 4, 16]) {
        const centro = zoom === 1 ? null : { x: w / 3, y: h / 4 };
        const vista = encuadre(area, { ancho: w, alto: h }, zoom, centro);
        const aPantalla = (x, y) => [vista.estilo.left + x * vista.escala, vista.estilo.top + y * vista.escala];
        for (const [x, y] of [[0, 0], [w, h], [0, h], [w, 0], [w / 2, h / 2], [90.2, 137.9]]) {
          const p = puntoEnPlano(vista, { ancho: w, alto: h }, ...aPantalla(x, y));
          assert.ok(p && Math.abs(p.x - x) < 1e-8 && Math.abs(p.y - y) < 1e-8, `${x},${y} zoom ${zoom}`);
        }
        for (const [x, y] of [[-0.5, 10], [w + 0.5, 10], [10, -0.5], [10, h + 0.5]]) {
          assert.equal(puntoEnPlano(vista, { ancho: w, alto: h }, ...aPantalla(x, y)), null, `${x},${y}`);
        }
      }
    });
  }
}

test('RV-U10 · escala inválida no produce un punto', () => {
  assert.equal(puntoEnPlano({ escala: 0, estilo: { left: 0, top: 0 } }, { ancho: 10, alto: 10 }, 5, 5), null);
});

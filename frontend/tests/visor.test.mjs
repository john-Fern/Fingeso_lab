import test from 'node:test';
import assert from 'node:assert/strict';
import { encuadre } from '../src/utils/visor.ts';

// RF-03/05. Los bordes y los centros fraccionarios comparten la transformación.
for (const ancho of [375, 1440]) {
  for (const [w, h] of [[640, 640], [1920, 1080], [400, 1600]]) {
    test(`RF-03/05 · ${w}×${h} en ${ancho}px`, () => {
      const area = { ancho, alto: 510 };
      for (const zoom of [1, 2, 4, 16]) {
        const centro = zoom === 1 ? null : { x: w / 3, y: h / 4 };
        const { estilo, aOriginal } = encuadre(area, { ancho: w, alto: h }, zoom, centro);
        if (!centro) {
          assert.ok(estilo.left >= 15.99 && estilo.top >= 15.99);
          assert.ok(estilo.width <= ancho && estilo.height <= area.alto);
        }
        for (const [x, y] of [[0, 0], [w, h], [0, h], [w, 0], [90.2, 137.9]]) {
          const p = aOriginal(estilo.left + x * estilo.width / w, estilo.top + y * estilo.height / h);
          assert.ok(Math.abs(p.x - x) < 1e-8 && Math.abs(p.y - y) < 1e-8);
        }
        assert.deepEqual(aOriginal(-1e6, 1e6), { x: 0, y: h });
      }
    });
  }
}

// Las ayudas no se salen de la pantalla (E7.32).
import assert from "node:assert/strict";
import { test } from "node:test";

const { situar } = await import("../src/lib/posicion.ts");

const ventana = { ancho: 390, alto: 700 };
const texto = { ancho: 288, alto: 100 };

test("debajo si cabe y encima si no", () => {
  assert.deepEqual(situar({ top: 100, bottom: 144, left: 180, width: 44 }, texto, ventana), { x: 58, y: 148 });
  assert.equal(situar({ top: 640, bottom: 684, left: 180, width: 44 }, texto, ventana).y, 536);
});

test("nunca se sale por los lados ni cuando no cabe arriba ni abajo", () => {
  assert.equal(situar({ top: 100, bottom: 144, left: 0, width: 44 }, texto, ventana).x, 8);
  assert.equal(situar({ top: 100, bottom: 144, left: 346, width: 44 }, texto, ventana).x, 94);
  const alta = situar({ top: 300, bottom: 344, left: 100, width: 44 }, { ancho: 288, alto: 600 }, ventana);
  assert.equal(alta.y, 92);
});

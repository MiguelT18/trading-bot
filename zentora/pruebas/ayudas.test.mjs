// Las ayudas de la ficha dicen las cifras de la operación (E7.21).
import assert from "node:assert/strict";
import { test } from "node:test";

const { ayudaRelacion, ayudaSpread, ayudaSwap } = await import("../src/lib/formato.ts");

const ficha = { relacion: 1.9, ganancia: 10.89, perdida: 5.72, spread: 0.18, swap_noche: 0.23 };

test("la relación cita lo que se gana y lo que se pierde", () => {
  assert.match(ayudaRelacion(ficha), /ganarías 1,90 \(10,89 USD frente a 5,72 USD\)/);
  assert.doesNotMatch(ayudaRelacion({ ...ficha, relacion: null, ganancia: null }), /Aquí/);
});

test("el spread está contado y el swap no", () => {
  assert.match(ayudaSpread(ficha), /como mínimo 0,18 USD, ya contados/);
  assert.match(ayudaSwap(ficha), /pagarías 0,23 USD por noche, sin contar/);
  assert.match(ayudaSwap({ ...ficha, swap_noche: -0.4 }), /cobrarías 0,40 USD/);
});

// El aspecto del gráfico (E7.35).
import assert from "node:assert/strict";
import { test } from "node:test";

const { ASPECTOS, esAspecto } = await import("../src/lib/aspectos.ts");

test("solo se recupera un aspecto que exista", () => {
  assert.deepEqual(ASPECTOS.map(([clave]) => clave), ["velas", "rellenas", "barras", "linea", "area"]);
  assert.ok(ASPECTOS.every(([clave]) => esAspecto(clave)));
  assert.equal(esAspecto("renko"), false);
  assert.equal(esAspecto(null), false);
});

// Los titulares: solo entran completos y con enlace seguro.
import assert from "node:assert/strict";
import { test } from "node:test";

const { hace, limpiarNoticias } = await import("../src/lib/noticias.ts");

test("descarta lo incompleto y los enlaces que no son https", () => {
  const buena = { titulo: "El oro cae", fuente: "FXStreet", enlace: "https://a.es/1", hora: 1 };
  const datos = { noticias: [buena, { ...buena, enlace: "javascript:alert(1)" }, { titulo: "sin más" }, null] };
  assert.deepEqual(limpiarNoticias(datos), [buena]);
  assert.deepEqual(limpiarNoticias(undefined), []);
});

test("dice cuánto hace", () => {
  const ahora = 1_000_000_000;
  assert.equal(hace(ahora / 1000 - 5 * 60, ahora), "hace 5 min");
  assert.equal(hace(ahora / 1000 - 3 * 3600, ahora), "hace 3 h");
  assert.equal(hace(ahora / 1000 - 26 * 3600, ahora), "hace 1 día");
});

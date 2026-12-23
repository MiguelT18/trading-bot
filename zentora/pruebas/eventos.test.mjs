// Cuándo se publica cada dato, dicho en UTC.
import assert from "node:assert/strict";
import { test } from "node:test";

const { cuando, inminente } = await import("../src/lib/eventos.ts");

const AHORA = Date.UTC(2027, 0, 7, 20, 0);
const a = (dia, hora) => Date.UTC(2027, 0, dia, hora, 30) / 1000;

test("hoy, mañana o con su fecha", () => {
  assert.equal(cuando(a(7, 21), AHORA), "hoy 21:30 UTC");
  assert.equal(cuando(a(8, 13), AHORA), "mañana 13:30 UTC");
  assert.match(cuando(a(13, 13), AHORA), /^13 ene\.?, 13:30 UTC$/);
});

test("es inminente a menos de un día", () => {
  assert.equal(inminente({ hora: a(8, 13) }, AHORA), true);
  assert.equal(inminente({ hora: a(13, 13) }, AHORA), false);
});

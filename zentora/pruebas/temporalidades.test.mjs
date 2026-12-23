// Temporalidades agrupadas y favoritas (E7.34).
import assert from "node:assert/strict";
import { test } from "node:test";

const { agrupar, alternar, ordenadas, sonFavoritas } = await import("../src/lib/temporalidades.ts");

const TODAS = ["1m", "5m", "15m", "30m", "1H", "4H", "1D"];

test("se agrupan en minutos, horas y días", () => {
  assert.deepEqual(agrupar(TODAS).map((g) => [g.nombre, g.valores.length]), [["Minutos", 4], ["Horas", 2], ["Días", 1]]);
  assert.deepEqual(agrupar(["1H"]).map((g) => g.nombre), ["Horas"]);
});

test("las favoritas se ponen y se quitan, y salen de menor a mayor", () => {
  const marcadas = alternar(alternar([], "1H"), "1m");
  assert.deepEqual(ordenadas(marcadas, TODAS), ["1m", "1H"]);
  assert.deepEqual(alternar(marcadas, "1H"), ["1m"]);
  assert.equal(sonFavoritas([]), true);
  assert.equal(sonFavoritas("1H"), false);
});

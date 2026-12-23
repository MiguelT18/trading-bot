// Las cuentas del panel: curva, peor caída, días en ganancia y en pérdida y calendario.
import assert from "node:assert/strict";
import { test } from "node:test";

const { agrupar, calendario, cerradas, delPeriodo, resumir } = await import("../src/lib/estadisticas.ts");

const op = (id, cerrada, r, mercado = "BTCUSD") => ({
  id, mercado, creada: "2026-12-01T10:00:00", cerrada, resultado_r: r, perdida_usd: 10,
});
const operaciones = [
  op("c", "2026-12-10T12:00:00", -1),
  op("a", "2026-12-08T12:00:00", 2),
  op("abierta", null, null),
  op("b", "2026-12-08T15:00:00", -0.5, "XAUUSD"),
  op("d", "2026-12-11T12:00:00", -1),
];

test("solo las cerradas, en orden, con su importe estimado", () => {
  const lista = cerradas(operaciones);
  assert.deepEqual(lista.map((o) => o.id), ["a", "b", "c", "d"]);
  assert.equal(lista[0].usd, 20);
});

test("el resumen cuenta días verdes y rojos y la peor caída", () => {
  const r = resumir(cerradas(operaciones));
  assert.equal(r.total_r, -0.5);
  assert.equal(r.aciertos_pct, 25);
  assert.equal(r.factor, 0.8);
  assert.equal(r.caida_r, 2.5);
  assert.deepEqual([r.dias_verdes, r.dias_rojos], [1, 2]);
  assert.equal(r.mejor_dia.nombre, "2026-12-08");
  assert.equal(r.mejor_dia.r, 1.5);
  assert.equal(r.peor_dia.r, -1);
});

test("sin operaciones no inventa cifras", () => {
  const r = resumir([]);
  assert.deepEqual([r.aciertos_pct, r.media_r, r.factor, r.mejor_dia, r.peor_dia], [null, null, null, null, null]);
});

test("el periodo cuenta días enteros hasta hoy", () => {
  const lista = cerradas(operaciones);
  assert.equal(delPeriodo(lista, "30", new Date("2026-12-23T12:00:00")).length, 4);
  assert.equal(delPeriodo(lista, "30", new Date("2027-01-08T12:00:00")).length, 2);
});

test("el calendario empieza en lunes y reparte por mercado", () => {
  const lista = cerradas(operaciones);
  const semanas = calendario(agrupar(lista, (o) => o.dia), 2026, 11);
  assert.equal(semanas[0][0], null); // El 1 de diciembre de 2026 es martes.
  assert.equal(semanas[0][1].numero, 1);
  assert.equal(semanas[1][1].grupo.operaciones, 2); // Martes 8.
  assert.deepEqual(agrupar(lista, (o) => o.mercado).map((g) => [g.nombre, g.r]), [["BTCUSD", 0], ["XAUUSD", -0.5]]);
});

// Las velas que el navegador ya tiene (E7.29).
import assert from "node:assert/strict";
import { test } from "node:test";

const { consulta, guardar, juntar, leer, MAXIMO_GUARDADAS } = await import("../src/lib/velas.ts");

const vela = (time, close = 1) => ({ time, open: 1, high: 2, low: 0, close });
const eurusd = { mercado: "EURUSD", temporalidad: "1m" };

test("con velas guardadas se pide desde la penúltima", () => {
  assert.equal(consulta(eurusd, undefined), "mercado=EURUSD&temporalidad=1m");
  assert.match(consulta(eurusd, [vela(60), vela(120), vela(180)]), /desde=120$/);
});

test("lo nuevo pisa lo guardado y una respuesta entera lo sustituye", () => {
  const antes = [vela(60), vela(120)];
  const juntas = juntar(antes, { velas: [vela(120, 5), vela(180)], parcial: true });
  assert.deepEqual(juntas.map((v) => [v.time, v.close]), [[60, 1], [120, 5], [180, 1]]);
  assert.deepEqual(juntar(antes, { velas: [vela(900)] }), [vela(900)]);
  assert.equal(juntar(antes, { velas: [], parcial: true }), antes);
});

test("conserva las combinaciones usadas hace poco y no guarda respuestas vacías", () => {
  const de = (n) => ({ mercado: `M${n}`, temporalidad: "1m" });
  for (let n = 0; n < MAXIMO_GUARDADAS; n++) guardar(de(n), [vela(n)]);
  leer(de(0));
  guardar(de(MAXIMO_GUARDADAS), [vela(1)]);
  assert.ok(leer(de(0)));
  assert.equal(leer(de(1)), undefined);
  guardar(eurusd, []);
  assert.equal(leer(eurusd), undefined);
});

import assert from "node:assert/strict";
import { test } from "node:test";

import { leerSesion, paraGuardar, resultado } from "../src/lib/cuenta.ts";

test("al guardar no salen el saldo ni el riesgo", () => {
  const operacion = { entrada: "1.2", stop: "1.19", objetivo: "", lote: "0.1", saldo: "5000", riesgo: "0.5" };
  assert.deepEqual(paraGuardar(operacion, "EURUSD", "15m", "  rebote "), {
    mercado: "EURUSD",
    temporalidad: "15m",
    entrada: 1.2,
    stop: 1.19,
    objetivo: null,
    lote: 0.1,
    motivo: "rebote",
  });
});

test("el resultado en R lleva su signo", () => {
  assert.equal(resultado(2), "+2 R");
  assert.equal(resultado(-1), "−1 R");
  assert.equal(resultado(0), "0 R");
});

test("con una API sin cuentas la app sigue funcionando, y con la API caída espera", async (t) => {
  t.mock.method(globalThis, "fetch", async () => new Response('{"error": "No existe."}', { status: 404 }));
  assert.deepEqual(await leerSesion(), { activa: false, usuario: null });
  t.mock.method(globalThis, "fetch", async () => new Response("", { status: 502 }));
  await assert.rejects(leerSesion, /no responde/);
});

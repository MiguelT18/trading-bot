// Las sugerencias cambian con el mercado y son cortas.
import assert from "node:assert/strict";
import { test } from "node:test";

const { sugerencias } = await import("../src/lib/sugerencias.ts");

test("cada tipo de mercado tiene las suyas", () => {
  assert.ok(sugerencias("BTCUSD").includes("Noticias de BTC"));
  assert.ok(sugerencias("XAUUSD").includes("¿Qué mueve el oro?"));
  assert.ok(sugerencias("EURUSD").includes("Noticias del EUR"));
  assert.ok(sugerencias("Boom 1000").includes("¿Cómo son los spikes?"));
  assert.ok(!sugerencias("Step 100").some((s) => /Noticias|datos/.test(s))); // A los sintéticos no los mueven.
});

test("son pocas y cortas", () => {
  for (const mercado of [undefined, "BTCUSD", "US SP 500", "Crash 500", "USDJPY"]) {
    const lista = sugerencias(mercado);
    assert.ok(lista.length <= 4 && lista.every((s) => s.length <= 24), mercado);
  }
});

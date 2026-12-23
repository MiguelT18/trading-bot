// La conversación se recuerda por persona y mercado, y se olvida al salir.
import assert from "node:assert/strict";
import { test } from "node:test";

const { claveCharla, guardarCharla, leerCharla, olvidarCharlas } = await import("../src/lib/conversaciones.ts");

test("cada persona y mercado tiene la suya", () => {
  guardarCharla(claveCharla("ana", "BTCUSD"), { texto: "hola" });
  assert.deepEqual(leerCharla(claveCharla("ana", "BTCUSD")), { texto: "hola" });
  assert.equal(leerCharla(claveCharla("ana", "EURUSD")), undefined);
  assert.equal(leerCharla(claveCharla("luis", "BTCUSD")), undefined);
});

test("sin persona o sin mercado no se guarda, y al salir se borra todo", () => {
  guardarCharla(claveCharla("ana", undefined), { texto: "x" });
  assert.equal(leerCharla(""), undefined);
  olvidarCharlas();
  assert.equal(leerCharla(claveCharla("ana", "BTCUSD")), undefined);
});

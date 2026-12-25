// El formulario de la lista de espera: validación, éxito, error y campo trampa (E7.9).
import assert from "node:assert/strict";
import { test } from "node:test";

import { enviar, validar } from "../src/lib/lista.ts";

const DATOS = { nombre: "Ana Pérez", correo: "ana@ejemplo.com", web: "" };

test("avisa junto a cada campo", () => {
  assert.deepEqual(validar(DATOS), {});
  assert.deepEqual(Object.keys(validar({ ...DATOS, nombre: "  ", correo: "ana@" })), ["nombre", "correo"]);
});

test("éxito: envía también el campo trampa, para que lo juzgue el servidor", async (t) => {
  let pedido;
  t.mock.method(globalThis, "fetch", async (ruta, opciones) => {
    pedido = [ruta, JSON.parse(opciones.body)];
    return new Response("{}", { status: 200 });
  });
  assert.equal(await enviar(DATOS), null);
  assert.deepEqual(pedido, ["/api/solicitud", DATOS]);
});

test("error: un aviso que dice que lo escrito sigue, y el del límite tal cual", async (t) => {
  const falso = t.mock.method(globalThis, "fetch", async () => new Response("", { status: 502 }));
  assert.match(await enviar(DATOS), /sigue aquí/);
  falso.mock.mockImplementation(async () => new Response('{"error": "Demasiados envíos."}', { status: 429 }));
  assert.equal(await enviar(DATOS), "Demasiados envíos.");
  falso.mock.mockImplementation(async () => {
    throw new TypeError("sin red");
  });
  assert.match(await enviar(DATOS), /sigue aquí/);
});

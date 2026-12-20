// El proxy solo deja pasar peticiones dirigidas a este equipo (E7.2-a).
import assert from "node:assert/strict";
import { registerHooks } from "node:module";
import { test } from "node:test";

// Node pide la extensión en «next/server»; Next la resuelve solo al compilar.
registerHooks({
  resolve: (nombre, contexto, siguiente) => siguiente(nombre === "next/server" ? "next/server.js" : nombre, contexto),
});
const { proxy } = await import("../src/proxy.ts");

const responder = (host) => proxy({ headers: new Headers(host === undefined ? {} : { host }) });

test("deja pasar a este equipo, con o sin puerto", () => {
  for (const host of ["127.0.0.1", "127.0.0.1:3000", "localhost:3000"]) {
    assert.equal(responder(host).status, 200, host);
  }
});

test("rechaza otros nombres y la falta de nombre", async () => {
  for (const host of ["atacante.example", "127.0.0.1.atacante.example:3000", "localhost.atacante.example", undefined]) {
    const respuesta = responder(host);
    assert.equal(respuesta.status, 403, String(host));
    assert.ok((await respuesta.json()).error);
  }
});

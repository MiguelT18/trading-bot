// Un solo formato de cifras en toda la app (E7.14).
import assert from "node:assert/strict";
import { test } from "node:test";

const { precio, usd, variacion } = await import("../src/lib/formato.ts");

test("español, con punto de millar y los decimales del mercado", () => {
  assert.equal(precio(48856.45, 2), "48.856,45");
  assert.equal(precio(1234, 2), "1.234,00");
  assert.equal(precio(1.08425, 5), "1,08425");
  assert.equal(precio(39125, 0), "39.125");
});

test("los importes en dólares, siempre con dos decimales", () => {
  assert.equal(usd(4.2), "4,20 USD");
  assert.equal(usd(-1500), "-1.500,00 USD");
});

test("el cambio del día lleva su signo y su sentido", () => {
  assert.deepEqual(variacion(102, 100), { sentido: "sube", texto: "+2,00 %" });
  assert.deepEqual(variacion(99, 100), { sentido: "baja", texto: "-1,00 %" });
  assert.deepEqual(variacion(99.999999, 100), { sentido: "igual", texto: "0,00 %" });
});

test("los precios guardados solo valen si son de hace poco", async () => {
  const { leerPrecios } = await import("../src/lib/mercados.ts");
  const texto = JSON.stringify({ cuando: 1000, precios: { EURUSD: { precio: 1.1 } } });
  assert.equal(leerPrecios(texto, 2000).EURUSD.precio, 1.1);
  assert.deepEqual(leerPrecios(texto, 1000 + 11 * 60_000), {});
  assert.deepEqual(leerPrecios("roto", 2000), {});
  assert.deepEqual(leerPrecios(null, 2000), {});
});

test("cada sintético tiene su familia y su descripción, y cabe en una pestaña", async () => {
  const { fichaMercado, pestanaDe } = await import("../src/lib/mercados.ts");
  assert.deepEqual(fichaMercado("Volatility 75 (1s)"), {
    descripcion: "Volatilidad fija del 75 %, cada segundo",
    grupo: "Volatilidad",
  });
  assert.equal(fichaMercado("Step 100").descripcion, "Avanza a pasos de 0,1");
  assert.equal(fichaMercado("Boom 500").grupo, "Boom");
  assert.equal(fichaMercado("EURUSD").grupo, "Divisas");
  assert.equal(pestanaDe({ grupo: "crash" }), "crash");
  const { nombreCorto } = await import("../src/lib/mercados.ts");
  assert.equal(nombreCorto("Volatility 100 (1s)"), "Vol 100 (1s)");
  assert.equal(pestanaDe({}), "reales");
});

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

test("los sintéticos se leen en español y el nombre interno sigue sirviendo para buscar", async () => {
  const { fichaMercado, nombreCorto, textoBuscable } = await import("../src/lib/mercados.ts");
  assert.deepEqual(fichaMercado("Volatility 75 (1s)"), {
    titulo: "Volatilidad 75 · cada segundo",
    descripcion: "Volatility 75 (1s)",
    grupo: "Volatilidad cada segundo",
    pestana: "sinteticos",
  });
  assert.equal(fichaMercado("Jump 50").titulo, "Saltos 50");
  assert.equal(fichaMercado("Range Break 100").titulo, "Ruptura de rango 100");
  assert.equal(fichaMercado("Step 100").titulo, "Escalón 100");
  assert.equal(fichaMercado("Boom 500").titulo, "Boom 500");
  for (const buscado of ["Volatility 75", "Volatilidad 75"]) assert.ok(textoBuscable("Volatility 75").includes(buscado));
  assert.equal(nombreCorto("Volatility 100 (1s)"), "Vol 100 (1s)");
});

test("cada mercado real cae en su pestaña y su grupo", async () => {
  const { fichaMercado } = await import("../src/lib/mercados.ts");
  assert.deepEqual(
    ["BTCUSD", "EURUSD", "XAGUSD", "Japan 225"].map((n) => [fichaMercado(n).pestana, fichaMercado(n).grupo]),
    [["cripto", "Principales"], ["divisas", "Pares principales"], ["metales", "Oro y plata"], ["indices", "Asia"]],
  );
});

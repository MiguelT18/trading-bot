// Quitar una operación: qué dice la confirmación y el ajuste que se guarda (E7.23).
import assert from "node:assert/strict";
import { test } from "node:test";

const { describirOperacion } = await import("../src/lib/formato.ts");
const { leerGuardado, siNo } = await import("../src/lib/guardado.ts");

const operacion = { entrada: "47028.86", stop: "46475.12", objetivo: "48136.33", lote: "0.01", saldo: "5000", riesgo: "" };

test("la confirmación dice qué operación se quita, sin datos de la cuenta", () => {
  assert.equal(
    describirOperacion(operacion, "BTCUSD", 2),
    "Compra de 0,01 lotes en BTCUSD: entrada 47.028,86, stop 46.475,12 y objetivo 48.136,33.",
  );
  assert.match(describirOperacion({ ...operacion, stop: "48000", objetivo: "" }, "BTCUSD", 2), /^Venta .* stop 48\.000,00\.$/);
  assert.match(describirOperacion({ ...operacion, stop: "" }, "BTCUSD", 2), /^Operación .* stop sin poner/);
});

test("preguntar está activado mientras no se guarde lo contrario", () => {
  assert.equal(leerGuardado(null, true, siNo), true);
  assert.equal(leerGuardado("false", true, siNo), false);
  assert.equal(leerGuardado("true", true, siNo), true);
  assert.equal(leerGuardado('"no"', true, siNo), true);
  assert.equal(leerGuardado("{roto", true, siNo), true);
});

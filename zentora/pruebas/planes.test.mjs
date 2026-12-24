// Los planes de entrada: solo entran completos, y pasan a la ficha con el riesgo de su perfil.
import assert from "node:assert/strict";
import { test } from "node:test";

const { limpiarPlanes, operacionDe } = await import("../src/lib/planes.ts");

const plan = {
  perfil: "conservador", direccion: "compra", entrada: 96, stop: 92, objetivo: 110, relacion: 3.5,
  acierto_minimo_pct: 22, riesgo_pct: 0.5, tendencia: "a favor", espera: "Espera.", anula: "Descártalo.",
};

test("descarta lo incompleto", () => {
  assert.deepEqual(limpiarPlanes([plan, { ...plan, stop: "92" }, { ...plan, perfil: "todo" }, null]), [plan]);
  assert.deepEqual(limpiarPlanes(undefined), []);
});

test("va con el lote mínimo y, si hay saldo, con el riesgo del perfil", () => {
  assert.deepEqual(operacionDe(plan, 2, 0.01, ""), {
    entrada: "96.00", stop: "92.00", objetivo: "110.00", lote: "0.01", saldo: "", riesgo: "",
  });
  assert.equal(operacionDe(plan, 2, 0.01, "500").riesgo, "0.5");
});

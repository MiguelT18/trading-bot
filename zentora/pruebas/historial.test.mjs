// El historial: solo entra lo completo, se sigue la conversación y la cita se recorta.
import assert from "node:assert/strict";
import { test } from "node:test";

const { citaDe, limpiarHistorial, nuevaConversacion, CITA_MAXIMA } = await import("../src/lib/historial.ts");

const turno = {
  id: "a", temporalidad: "15m", pregunta: "hola", cita: "", pasos: [], proveedor: "", modelo: "",
  reaccion_pregunta: "", reaccion_respuesta: "",
};
const charla = { id: "c", mercado: "EURUSD", titulo: "hola", momento: "2026-12-24", turnos: [turno] };

test("descarta lo incompleto", () => {
  const datos = { conversaciones: [charla, { ...charla, titulo: 1 }, { ...charla, turnos: [{}] }, null] };
  assert.deepEqual(limpiarHistorial(datos), [charla]);
  assert.deepEqual(limpiarHistorial(null), []);
});

test("sigue con su identificador y da uno nuevo si no tenía", () => {
  const id = "11111111-1111-1111-1111-111111111111";
  assert.equal(nuevaConversacion(id), id);
  assert.notEqual(nuevaConversacion("EURUSD|2026-12-23"), "EURUSD|2026-12-23");
});

test("la cita no pasa del máximo", () => {
  assert.equal(citaDe("corta"), "corta");
  assert.equal(citaDe("x".repeat(500)).length, CITA_MAXIMA);
});

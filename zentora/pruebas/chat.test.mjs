// Lo que el chat envía y acepta (E7.4): nunca el saldo, y solo respuestas con la forma esperada.
import assert from "node:assert/strict";
import { test } from "node:test";

const { armarPeticion, dibujosHasta, limpiarRespuesta, recortarHistorial, textoDeNexa } = await import("../src/lib/chat.ts");

const seleccion = { mercado: "EURUSD", temporalidad: "15m" };
const operacion = { entrada: "1.2", stop: "1.19", objetivo: "1.23", lote: "0.1", saldo: "5000", riesgo: "1" };
const dibujo = { tipo: "linea", nivel: "stop", precio: 1.19, hora: 100, lado: "abajo", etiqueta: "Stop" };

test("de la operación solo van los precios y el lote, nunca el saldo ni el riesgo", () => {
  const cuerpo = armarPeticion(seleccion, " ¿Qué ves? ", [], operacion);
  assert.deepEqual(cuerpo.operacion, { entrada: 1.2, stop: 1.19, objetivo: 1.23, lote: 0.1 });
  assert.equal(cuerpo.pregunta, "¿Qué ves?");
  assert.ok(!JSON.stringify(cuerpo).includes("saldo") && !JSON.stringify(cuerpo).includes("riesgo"));
});

test("el modelo solo va si se ha elegido uno", () => {
  assert.ok(!("modelo" in armarPeticion(seleccion, "hola", [], undefined)));
  assert.ok(!("modelo" in armarPeticion(seleccion, "hola", [], undefined, "")));
  assert.equal(armarPeticion(seleccion, "hola", [], undefined, "z-ai/glm-5.3:free").modelo, "z-ai/glm-5.3:free");
});

test("sin operación colocada, o con precios que no valen, no se envía operación", () => {
  for (const mala of [undefined, { ...operacion, entrada: "" }, { ...operacion, stop: "abc" }, { ...operacion, stop: "-1" }]) {
    assert.ok(!("operacion" in armarPeticion(seleccion, "hola", [], mala)));
  }
  assert.deepEqual(armarPeticion(seleccion, "hola", [], { ...operacion, objetivo: "", lote: "" }).operacion, {
    entrada: 1.2,
    stop: 1.19,
  });
});

test("el historial se recorta a los límites de la API", () => {
  const largo = Array.from({ length: 12 }, (_, n) => ({ rol: n % 2 ? "nexa" : "usuario", texto: `m${n}` }));
  assert.deepEqual(recortarHistorial(largo).map((m) => m.texto), ["m4", "m5", "m6", "m7", "m8", "m9", "m10", "m11"]);
  const enorme = Array.from({ length: 8 }, () => ({ rol: "nexa", texto: "x".repeat(2000) }));
  const recortado = recortarHistorial(enorme);
  assert.ok(recortado.every((m) => m.texto.length === 1500));
  assert.ok(recortado.reduce((suma, m) => suma + m.texto.length, 0) <= 6000 && recortado.length === 4);
});

test("acepta la respuesta esperada y descarta los dibujos raros", () => {
  const limpia = limpiarRespuesta({
    formato: "json",
    proveedor: "OpenRouter",
    modelo: "google/gemma-4-31b-it:free",
    de_reserva: false,
    pasos: [
      { texto: "<b>Hola</b>", dibujos: [dibujo, { ...dibujo, tipo: "circulo" }, { ...dibujo, precio: "1" }, null, { ...dibujo, hora: NaN }] },
      { texto: "Fin." },
    ],
  });
  assert.deepEqual(limpia.pasos[0], { texto: "<b>Hola</b>", dibujos: [dibujo] }); // El HTML sigue siendo texto.
  assert.deepEqual(limpia.pasos[1].dibujos, []);
  assert.equal(limpia.de_reserva, false);
  assert.equal(limpia.proveedor, "OpenRouter");
  assert.equal(limpiarRespuesta({ proveedor: 5, pasos: [{ texto: "Hola." }] }).proveedor, "");
});

test("rechaza lo que no se puede mostrar", () => {
  for (const mala of [null, "texto", [], {}, { pasos: [] }, { pasos: "no" }, { pasos: [{ texto: "" }] }, { pasos: [null] }, { pasos: [{ texto: 5 }] }]) {
    assert.equal(limpiarRespuesta(mala), null, JSON.stringify(mala));
  }
});

test("cada paso dibuja al mostrarse", () => {
  const pasos = [
    { texto: "Uno.", dibujos: [dibujo] },
    { texto: "Dos.", dibujos: [{ ...dibujo, nivel: "entrada" }, { ...dibujo, nivel: "objetivo" }] },
  ];
  assert.equal(dibujosHasta(pasos, 0).length, 0);
  assert.equal(dibujosHasta(pasos, 1).length, 1);
  assert.deepEqual(dibujosHasta(pasos, 2).map((d) => d.nivel), ["stop", "entrada", "objetivo"]);
  assert.equal(textoDeNexa(pasos), "Uno. Dos.");
});

test("lo dictado se añade a lo escrito y no pasa del máximo", async () => {
  const { unirDictado, PREGUNTA_MAXIMA } = await import("../src/lib/chat.ts");
  assert.equal(unirDictado("", " hola "), "hola");
  assert.equal(unirDictado("Mira ", "el stop"), "Mira el stop");
  assert.equal(unirDictado("Mira ", "  "), "Mira ");
  assert.equal(unirDictado("x".repeat(499), "abc").length, PREGUNTA_MAXIMA);
});

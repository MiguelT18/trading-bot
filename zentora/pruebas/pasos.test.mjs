// Los pasos de la explicación: moverse, repetir, borrar y deshacer (E7.20).
import assert from "node:assert/strict";
import { test } from "node:test";

const { abrir, avance, esDeshacer, recorrer, RECORRIDO } = await import("../src/lib/pasos.ts");

test("anterior y siguiente no se salen de los pasos", () => {
  assert.equal(recorrer(RECORRIDO, "anterior", 3).paso, 1);
  const dos = recorrer(RECORRIDO, "siguiente", 3);
  assert.equal(dos.paso, 2);
  assert.equal(recorrer(dos, "anterior", 3).paso, 1);
  assert.equal(recorrer({ ...RECORRIDO, paso: 3 }, "siguiente", 3).paso, 3);
});

test("deshacer devuelve los dibujos en el mismo paso", () => {
  const dos = recorrer(RECORRIDO, "siguiente", 3);
  const borrado = recorrer(dos, "borrar", 3);
  assert.equal(borrado.dibujos, "borrados");
  assert.deepEqual(recorrer(borrado, "deshacer", 3), dos);
});

test("cada vez que se enseña un paso, también al retroceder, sube la vuelta", () => {
  let r = RECORRIDO;
  const vueltas = ["siguiente", "siguiente", "anterior", "siguiente", "ver"].map((a) => (r = recorrer(r, a, 3)).vuelta);
  assert.deepEqual(vueltas, [1, 2, 3, 4, 5]);
});

test("cambiar de paso o repetir vuelve a dibujar", () => {
  const borrado = recorrer({ ...RECORRIDO, paso: 2 }, "borrar", 3);
  assert.equal(recorrer(borrado, "siguiente", 3).dibujos, "puestos");
  assert.deepEqual(recorrer(borrado, "repetir", 3), { paso: 1, dibujos: "puestos", vuelta: 1 });
});

test("Ctrl+Z deshace salvo al escribir en un campo", () => {
  const tecla = { key: "z", ctrlKey: true, metaKey: false, shiftKey: false, altKey: false, target: null };
  assert.ok(esDeshacer(tecla));
  assert.ok(esDeshacer({ ...tecla, ctrlKey: false, metaKey: true }));
  assert.ok(esDeshacer({ ...tecla, target: { closest: () => null } }));
  assert.ok(!esDeshacer({ ...tecla, target: { closest: () => ({}) } }));
  assert.ok(!esDeshacer({ ...tecla, ctrlKey: false }));
  assert.ok(!esDeshacer({ ...tecla, shiftKey: true }));
});

test("el trazo va de 0 a 1 y sin duración aparece entero", () => {
  assert.deepEqual([avance(100, 100, 200), avance(200, 100, 200), avance(900, 100, 200), avance(100, 100, 0)], [0, 0.5, 1, 1]);
});

test("volver a una respuesta anterior abre ese paso y lo dibuja de nuevo, aunque se hubiera borrado", () => {
  const borrado = recorrer({ ...RECORRIDO, vuelta: 4 }, "borrar", 3);
  assert.deepEqual(abrir(borrado, 2), { paso: 2, dibujos: "puestos", vuelta: 5 });
});

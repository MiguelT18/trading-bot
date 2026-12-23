// Los dibujos del trader: cambios, deshacer, guardado y qué se toca (E7.16).
import assert from "node:assert/strict";
import { test } from "node:test";

const { aplicar, horaDeIndice, indiceDeHora, leerTrazos, puntosDePartida, tocado, TRAZOS_MAXIMOS } = await import("../src/lib/trazos.ts");

const linea = { id: "a", tipo: "horizontal", puntos: [{ hora: 100, precio: 5 }] };
const vacia = { trazos: [], pasados: [] };

test("poner, mover y borrar se pueden deshacer en orden", () => {
  let h = aplicar(vacia, { accion: "poner", trazo: linea });
  h = aplicar(h, { accion: "cambiar", trazo: { ...linea, puntos: [{ hora: 100, precio: 9 }] } });
  h = aplicar(h, { accion: "borrar", id: "a" });
  assert.equal(h.trazos.length, 0);
  h = aplicar(h, { accion: "deshacer" });
  assert.equal(h.trazos[0].puntos[0].precio, 9);
  h = aplicar(h, { accion: "deshacer" });
  assert.equal(h.trazos[0].puntos[0].precio, 5);
  assert.deepEqual(aplicar(aplicar(h, { accion: "deshacer" }), { accion: "deshacer" }).trazos, []);
});

test("no se guardan más de los que caben", () => {
  let h = vacia;
  for (let i = 0; i <= TRAZOS_MAXIMOS; i++) h = aplicar(h, { accion: "poner", trazo: { ...linea, id: String(i) } });
  assert.equal(h.trazos.length, TRAZOS_MAXIMOS);
  assert.equal(h.trazos[0].id, "0", "no se pierde ninguno sin avisar");
});

test("lo guardado sin forma de dibujo se descarta", () => {
  const malos = [null, 3, { ...linea, tipo: "circulo" }, { ...linea, puntos: [] }, { ...linea, puntos: [{ hora: 1, precio: -1 }] }];
  assert.deepEqual(leerTrazos([...malos, linea]), [linea]);
  assert.deepEqual(leerTrazos("roto"), []);
});

test("un punto se sitúa entre las velas aunque haya huecos o quede fuera", () => {
  const horas = [100, 200, 500];
  assert.equal(indiceDeHora(horas, 200), 1);
  assert.equal(indiceDeHora(horas, 350), 1.5);
  assert.equal(indiceDeHora(horas, 0), -1);
  assert.equal(indiceDeHora(horas, 800), 3);
  for (const hora of [0, 150, 350, 800]) assert.equal(horaDeIndice(horas, indiceDeHora(horas, hora)), hora);
});

test("se toca un extremo, el cuerpo o nada", () => {
  const dibujos = [
    { id: "t", tipo: "tendencia", a: { x: 0, y: 100 }, b: { x: 100, y: 0 } },
    { id: "z", tipo: "zona", a: { x: 0, y: 200 }, b: { x: 0, y: 260 } },
  ];
  assert.deepEqual(tocado({ x: 1, y: 99 }, dibujos, 8), { id: "t", asa: 0 });
  assert.deepEqual(tocado({ x: 50, y: 52 }, dibujos, 8), { id: "t", asa: null });
  assert.deepEqual(tocado({ x: 130, y: -30 }, dibujos, 8), { id: "t", asa: null }, "la tendencia se prolonga a la derecha");
  assert.equal(tocado({ x: -30, y: 130 }, dibujos, 8), undefined, "pero no a la izquierda");
  assert.deepEqual(tocado({ x: 500, y: 201 }, dibujos, 8), { id: "z", asa: 0 });
  assert.deepEqual(tocado({ x: 500, y: 230 }, dibujos, 8), { id: "z", asa: null });
});

test("una tendencia puesta al revés se toca donde se ve", () => {
  const alReves = [{ id: "t", tipo: "tendencia", a: { x: 100, y: 0 }, b: { x: 0, y: 100 } }];
  assert.ok(tocado({ x: 130, y: -30 }, alReves, 8));
  assert.equal(tocado({ x: -30, y: 130 }, alReves, 8), undefined);
});

test("sin ratón, el dibujo sale en el último precio", () => {
  const velas = Array.from({ length: 40 }, (_, i) => ({ time: i + 1, high: 11, low: 9, close: 10 + i }));
  assert.deepEqual(puntosDePartida("horizontal", velas), [{ hora: 40, precio: 49 }]);
  assert.deepEqual(puntosDePartida("zona", velas).map((p) => p.precio), [51, 47]);
  assert.equal(puntosDePartida("tendencia", velas)[0].hora, 11);
  assert.deepEqual(puntosDePartida("tendencia", []), []);
});

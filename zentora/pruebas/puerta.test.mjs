// El desbloqueo de la portada: fin del vídeo, saltar, fallo, atasco y menos movimiento (E7.46).
import assert from "node:assert/strict";
import { test } from "node:test";

import { bloquea, crearPuerta, cuentaComoVisto, ESPERA_MS, PREVIA, puedeSaltar } from "../src/lib/puerta.ts";

const entrada = { reducido: false, visto: false, ancla: "" };

test("solo bloquea la primera vez, sin ancla y con movimiento", () => {
  assert.equal(bloquea(entrada), true);
  assert.equal(bloquea({ ...entrada, reducido: true }), false);
  assert.equal(bloquea({ ...entrada, visto: true }), false);
  assert.equal(bloquea({ ...entrada, ancla: "#lista" }), false);
});

test("saltar se activa al pasar de la mitad", () => {
  assert.equal(puedeSaltar(10, 20), false);
  assert.equal(puedeSaltar(10.1, 20), true);
  assert.equal(puedeSaltar(5, NaN), false);
});

test("el fin, saltar o un fallo abren una sola vez y paran el reloj", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  for (const motivo of ["fin", "saltar", "fallo"]) {
    const abierta = [];
    const puerta = crearPuerta((m) => abierta.push(m));
    puerta.esperar();
    puerta.abrir(motivo);
    puerta.abrir("fin");
    puerta.esperar();
    t.mock.timers.tick(ESPERA_MS * 2);
    assert.deepEqual(abierta, [motivo]);
  }
});

test("un vídeo que no avanza abre solo; si avanza o se pausa, no", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const abierta = [];
  const puerta = crearPuerta((m) => abierta.push(m));
  puerta.esperar();
  t.mock.timers.tick(ESPERA_MS - 1);
  puerta.esperar(); // Avanzó: el plazo vuelve a empezar.
  t.mock.timers.tick(ESPERA_MS - 1);
  puerta.quieto(); // Pausado por el usuario.
  t.mock.timers.tick(ESPERA_MS * 3);
  assert.deepEqual(abierta, []);
  puerta.esperar();
  t.mock.timers.tick(ESPERA_MS);
  assert.deepEqual(abierta, ["lento"]);
});

test("solo se da por visto al terminar o saltar", () => {
  assert.deepEqual(["fin", "saltar", "fallo", "lento", "enlace"].filter(cuentaComoVisto), ["fin", "saltar"]);
});

test("antes de que cargue la app ya bloquea, con las mismas reglas, y suelta solo", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const probar = ({ ruta = "/", ancla = "", reducido = false, visto = null, alto = 768 } = {}) => {
    const datos = {};
    new Function("location", "matchMedia", "sessionStorage", "document", "innerHeight", PREVIA)(
      { pathname: ruta, hash: ancla },
      () => ({ matches: reducido }),
      { getItem: () => visto },
      { documentElement: { dataset: datos } },
      alto,
    );
    return datos;
  };
  const datos = probar();
  assert.ok("previa" in datos);
  t.mock.timers.tick(ESPERA_MS * 2);
  assert.ok(!("previa" in datos));
  for (const caso of [{ ruta: "/app" }, { ancla: "#lista" }, { reducido: true }, { visto: "1" }, { alto: 256 }]) {
    assert.deepEqual(probar(caso), {}, JSON.stringify(caso));
  }
});

test("no bloquea a quien ya se desplazó o escribe, ni en una ventana muy baja", () => {
  const entrada = { reducido: false, visto: false, ancla: "" };
  assert.equal(bloquea({ ...entrada, usando: false, alto: 390 }), true);
  assert.equal(bloquea({ ...entrada, usando: true }), false);
  assert.equal(bloquea({ ...entrada, alto: 256 }), false);
});

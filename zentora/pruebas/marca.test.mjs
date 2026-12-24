import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const leer = (ruta) => readFileSync(new URL(`../${ruta}`, import.meta.url));

test("los iconos de pestaña y de móvil existen y miden lo que dicen", () => {
  assert.match(leer("src/app/layout.tsx").toString(), /\/marca\/favicon\.svg[\s\S]*\/marca\/icono-180\.png/);
  assert.match(leer("public/marca/favicon.svg").toString(), /<svg/);
  for (const lado of [180, 192, 512]) {
    const png = leer(`public/marca/icono-${lado}.png`);
    assert.deepEqual([png.readUInt32BE(16), png.readUInt32BE(20)], [lado, lado]);
  }
});

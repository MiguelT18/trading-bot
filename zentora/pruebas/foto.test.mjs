import assert from "node:assert/strict";
import test from "node:test";

import { recorte } from "../src/lib/foto.ts";

test("la foto se recorta al cuadrado del centro", () => {
  assert.deepEqual(recorte(400, 300), { x: 50, y: 0, lado: 300 });
  assert.deepEqual(recorte(300, 500), { x: 0, y: 100, lado: 300 });
  assert.deepEqual(recorte(192, 192), { x: 0, y: 0, lado: 192 });
});

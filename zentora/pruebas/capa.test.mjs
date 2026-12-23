// Solo la capa propia conoce la librería del gráfico (E7.15, DEC-069).
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { join, sep } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

const src = fileURLToPath(new URL("../src", import.meta.url));

test("ningún módulo fuera de src/capa importa la librería", () => {
  const culpables = readdirSync(src, { recursive: true })
    .filter((ruta) => /\.tsx?$/.test(ruta) && !ruta.startsWith(`capa${sep}`))
    .filter((ruta) => /from "lightweight-charts|import\("lightweight-charts/.test(readFileSync(join(src, ruta), "utf-8")));
  assert.deepEqual(culpables, []);
});

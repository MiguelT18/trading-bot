// Los dibujos del trader, sin React ni librería: cambios con deshacer, guardado y qué se ha tocado (E7.16).
export type TipoTrazo = "horizontal" | "tendencia" | "zona";
export type Punto = { hora: number; precio: number };
export type Trazo = { id: string; tipo: TipoTrazo; puntos: Punto[] };
export type Historia = { trazos: Trazo[]; pasados: Trazo[][] };
export type Cambio =
  | { accion: "poner"; trazo: Trazo }
  | { accion: "cambiar"; trazo: Trazo }
  | { accion: "borrar"; id: string }
  | { accion: "borrarTodos" }
  | { accion: "deshacer" };

export const TIPOS_TRAZO: Record<TipoTrazo, { nombre: string; puntos: number; ayuda: string }> = {
  horizontal: { nombre: "Línea horizontal", puntos: 1, ayuda: "Toca el precio donde va la línea." },
  tendencia: { nombre: "Línea de tendencia", puntos: 2, ayuda: "Toca el primer punto y luego el segundo." },
  zona: { nombre: "Zona", puntos: 2, ayuda: "Toca un borde de la zona y luego el otro." },
};
export const TRAZOS_MAXIMOS = 20; // Por mercado: con más, el gráfico no se lee.
const DESHACER_MAXIMO = 50;

export function aplicar({ trazos, pasados }: Historia, cambio: Cambio): Historia {
  if (cambio.accion === "deshacer") {
    return pasados.length === 0 ? { trazos, pasados } : { trazos: pasados.at(-1)!, pasados: pasados.slice(0, -1) };
  }
  // Lleno, no se pone otro: borrar el más antiguo sin avisar perdería un dibujo.
  if (cambio.accion === "poner" && trazos.length >= TRAZOS_MAXIMOS) return { trazos, pasados };
  const nuevos =
    cambio.accion === "poner"
      ? [...trazos, cambio.trazo]
      : cambio.accion === "cambiar"
        ? trazos.map((t) => (t.id === cambio.trazo.id ? cambio.trazo : t))
        : cambio.accion === "borrar"
          ? trazos.filter((t) => t.id !== cambio.id)
          : [];
  return { trazos: nuevos, pasados: [...pasados, trazos].slice(-DESHACER_MAXIMO) };
}

const positivo = (n: unknown) => typeof n === "number" && Number.isFinite(n) && n > 0;

/** Lo guardado, sin nada que no tenga la forma de un dibujo. */
export function leerTrazos(guardado: unknown): Trazo[] {
  if (!Array.isArray(guardado)) return [];
  return (guardado as Trazo[])
    .filter(
      (t) =>
        t !== null &&
        typeof t === "object" &&
        typeof t.id === "string" &&
        Object.hasOwn(TIPOS_TRAZO, t.tipo) &&
        Array.isArray(t.puntos) &&
        t.puntos.length === TIPOS_TRAZO[t.tipo].puntos &&
        t.puntos.every((p) => positivo(p?.hora) && positivo(p?.precio)),
    )
    .slice(-TRAZOS_MAXIMOS);
}

// Las velas no caen en cualquier hora (hay huecos de fin de semana): un punto se sitúa por su posición entre ellas,
// también fuera de las cargadas y aunque el dibujo se hiciera en otra temporalidad.
export function indiceDeHora(horas: readonly number[], hora: number): number {
  const n = horas.length;
  if (n < 2) return 0;
  if (hora <= horas[0]) return (hora - horas[0]) / (horas[1] - horas[0]);
  if (hora >= horas[n - 1]) return n - 1 + (hora - horas[n - 1]) / (horas[n - 1] - horas[n - 2]);
  let bajo = 0;
  let alto = n - 1;
  while (alto - bajo > 1) {
    const medio = (bajo + alto) >> 1;
    if (horas[medio] <= hora) bajo = medio;
    else alto = medio;
  }
  return bajo + (hora - horas[bajo]) / (horas[alto] - horas[bajo]);
}

export function horaDeIndice(horas: readonly number[], indice: number): number {
  const n = horas.length;
  if (n < 2) return horas[0] ?? 0;
  const i = Math.min(n - 2, Math.max(0, Math.floor(indice)));
  return Math.round(horas[i] + (indice - i) * (horas[i + 1] - horas[i]));
}

export type Pixel = { x: number; y: number };
/** Un dibujo en pantalla: la línea horizontal y la zona cruzan todo el ancho; la tendencia sigue a la derecha. */
export type EnPantalla = { id: string; tipo: TipoTrazo; a: Pixel; b: Pixel };

export function distanciaALinea(p: Pixel, uno: Pixel, otro: Pixel): number {
  // Puesta de derecha a izquierda es la misma línea.
  const [a, b] = otro.x < uno.x ? [otro, uno] : [uno, otro];
  const dx = b.x - a.x;
  const dy = b.y - a.y;
  const largo = dx * dx + dy * dy;
  // Desde el primer punto en adelante, sin fin: la línea de tendencia se prolonga.
  const t = largo === 0 ? 0 : Math.max(0, ((p.x - a.x) * dx + (p.y - a.y) * dy) / largo);
  return Math.hypot(p.x - a.x - t * dx, p.y - a.y - t * dy);
}

/** Qué hay bajo el puntero: un extremo (asa 0 o 1) o el dibujo entero (asa null). Gana el último puesto. */
export function tocado(p: Pixel, dibujos: readonly EnPantalla[], margen: number): { id: string; asa: number | null } | undefined {
  for (const d of [...dibujos].reverse()) {
    if (d.tipo === "tendencia") {
      const asa = [d.a, d.b].findIndex((e) => Math.hypot(p.x - e.x, p.y - e.y) <= margen);
      if (asa >= 0) return { id: d.id, asa };
      if (distanciaALinea(p, d.a, d.b) <= margen) return { id: d.id, asa: null };
    } else if (d.tipo === "horizontal") {
      if (Math.abs(p.y - d.a.y) <= margen) return { id: d.id, asa: null };
    } else {
      // Un borde de la zona cambia solo ese borde; por dentro se mueve entera.
      const asa = [d.a, d.b].findIndex((e) => Math.abs(p.y - e.y) <= margen / 2);
      if (asa >= 0) return { id: d.id, asa };
      if (p.y >= Math.min(d.a.y, d.b.y) && p.y <= Math.max(d.a.y, d.b.y)) return { id: d.id, asa: null };
    }
  }
}

/** Puntos para ponerlo sin ratón ni dedo: en el último precio y con las velas recientes. */
export function puntosDePartida(tipo: TipoTrazo, velas: readonly { time: number; high: number; low: number; close: number }[]): Punto[] {
  const ultima = velas.at(-1);
  if (!ultima) return [];
  const antes = velas.at(-30) ?? velas[0];
  const rangos = velas.slice(-50).map((v) => v.high - v.low).sort((a, b) => a - b);
  const rango = rangos[Math.floor(rangos.length / 2)];
  if (tipo === "horizontal") return [{ hora: ultima.time, precio: ultima.close }];
  if (tipo === "zona") return [{ hora: ultima.time, precio: ultima.close + rango }, { hora: ultima.time, precio: ultima.close - rango }];
  return [{ hora: antes.time, precio: antes.close }, { hora: ultima.time, precio: ultima.close }];
}

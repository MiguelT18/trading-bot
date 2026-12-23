// Las velas ya vistas o precargadas en este navegador: cambiar de temporalidad las pinta al momento (E7.29).
import type { Seleccion, Vela } from "./api";

export const MAXIMO_GUARDADAS = 60; // Combinaciones de mercado y temporalidad.
const CANTIDAD = 1000;
export type RespuestaVelas = { velas: Vela[]; parcial?: boolean };

const guardadas = new Map<string, Vela[]>(); // El orden del mapa es el de uso: la primera es la más antigua.
const clave = ({ mercado, temporalidad }: Seleccion) => `${mercado}|${temporalidad}`;

export function guardar(seleccion: Seleccion, velas: Vela[]) {
  if (velas.length === 0) return;
  guardadas.delete(clave(seleccion));
  guardadas.set(clave(seleccion), velas);
  if (guardadas.size > MAXIMO_GUARDADAS) guardadas.delete(guardadas.keys().next().value!);
}

export function leer(seleccion: Seleccion): Vela[] | undefined {
  const velas = guardadas.get(clave(seleccion));
  if (velas) guardar(seleccion, velas);
  return velas;
}

/** Con velas guardadas solo se piden las últimas: desde la penúltima, para confirmar la que acaba de cerrar. */
export function consulta(seleccion: Seleccion, antes: Vela[] | undefined): string {
  const desde = (antes?.at(-2) ?? antes?.at(-1))?.time;
  return String(new URLSearchParams({ ...seleccion, ...(desde === undefined ? {} : { desde: String(desde) }) }));
}

/** Lo que queda tras una respuesta: la entera, o lo guardado con lo nuevo encima. */
export function juntar(antes: Vela[] | undefined, { velas, parcial }: RespuestaVelas): Vela[] {
  if (!parcial || !antes) return velas;
  if (velas.length === 0) return antes;
  return [...antes.filter((v) => v.time < velas[0].time), ...velas].slice(-CANTIDAD);
}

// Comunicación con el servicio de Python: tipos de sus respuestas y cómo pedirlas.
import type { UTCTimestamp } from "lightweight-charts";

export type Vela = { time: UTCTimestamp; open: number; high: number; low: number; close: number };
export type Opciones = { indices: string[]; temporalidades: string[] };
export type Seleccion = { indice: string; temporalidad: string };

export async function pedir<T>(url: string, signal?: AbortSignal): Promise<T> {
  const respuesta = await fetch(url, { signal, cache: "no-store" });
  const datos = await respuesta.json().catch(() => null);
  if (!respuesta.ok || !datos) {
    throw new Error(datos?.error ?? "El servicio de Python no responde.");
  }
  return datos as T;
}

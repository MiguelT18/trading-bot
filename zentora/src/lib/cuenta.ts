// La cuenta: quién ha iniciado sesión, lo que guarda y cómo se manda. Nexa es la única que habla con Supabase.
import type { Operacion } from "./api";

export type Usuario = { usuario: string; nombre: string };
export type Sesion = { activa: boolean; usuario: Usuario | null };
export type Guardada = {
  id: string;
  creada: string;
  mercado: string;
  temporalidad: string;
  direccion: "compra" | "venta";
  entrada: number;
  stop: number;
  objetivo: number | null;
  lote: number;
  motivo: string;
  salida: number | null;
  resultado_r: number | null;
};
export type Perfil = {
  operaciones: number;
  abiertas: number;
  cerradas: number;
  preguntas: number;
  mercados: [string, number][];
  temporalidades: [string, number][];
  preguntas_mercados: [string, number][];
  compras: number;
  ventas: number;
  relacion_mediana: number | null;
  perdida_mediana_usd: number | null;
  con_motivo_pct: number | null;
  aciertos_pct: number | null;
  r_media: number | null;
  r_total: number | null;
  aviso: string | null;
};

export const SESION_TERMINADA = "zentora-sesion"; // Evento: hay que volver a comprobar la sesión.

export async function enviar<T>(url: string, cuerpo: unknown): Promise<T> {
  const respuesta = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(cuerpo),
    cache: "no-store",
  }).catch(() => null);
  const datos = await respuesta?.json().catch(() => null);
  if (!respuesta?.ok || !datos) {
    if (datos?.codigo === "sesion") dispatchEvent(new Event(SESION_TERMINADA));
    throw new Error(datos?.error ?? "Nexa no responde.");
  }
  return datos as T;
}

/** Lo que se apunta de la operación colocada. El saldo y el % de riesgo no salen del navegador. */
export function paraGuardar(operacion: Operacion, mercado: string, temporalidad: string, motivo: string) {
  const numero = (texto: string) => (texto === "" ? null : Number(texto));
  return {
    mercado,
    temporalidad,
    entrada: numero(operacion.entrada),
    stop: numero(operacion.stop),
    objetivo: numero(operacion.objetivo),
    lote: numero(operacion.lote),
    motivo: motivo.trim(),
  };
}

export const resultado = (r: number) => `${r > 0 ? "+" : r < 0 ? "−" : ""}${Math.abs(r).toLocaleString("es-ES", { maximumFractionDigits: 2 })} R`;

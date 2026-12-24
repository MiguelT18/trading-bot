// Los planes de entrada que manda Nexa: qué se acepta y cómo se ponen en la ficha.
import type { Operacion } from "./api";

export const PERFILES = [
  { valor: "prudente", texto: "Prudente", cuando: "Espero a que se confirme" },
  { valor: "equilibrado", texto: "Equilibrado", cuando: "Entro al llegar a la zona" },
  { valor: "agresivo", texto: "Agresivo", cuando: "Entro al precio actual" },
] as const;
export type Riesgo = (typeof PERFILES)[number]["valor"];
export const esPerfil = (valor: unknown): valor is Riesgo => PERFILES.some((p) => p.valor === valor);

export type Plan = {
  perfil: Riesgo;
  direccion: "compra" | "venta";
  entrada: number;
  stop: number;
  objetivo: number;
  relacion: number;
  acierto_minimo_pct: number;
  riesgo_pct: number;
  tendencia: string;
  espera: string;
  anula: string;
};

const NUMEROS = ["entrada", "stop", "objetivo", "relacion", "acierto_minimo_pct", "riesgo_pct"] as const;
const TEXTOS = ["tendencia", "espera", "anula"] as const;

export function limpiarPlanes(datos: unknown): Plan[] {
  if (!Array.isArray(datos)) return [];
  return datos.filter(
    (p): p is Plan =>
      esPerfil(p?.perfil) &&
      (p.direccion === "compra" || p.direccion === "venta") &&
      NUMEROS.every((campo) => Number.isFinite(p[campo])) &&
      TEXTOS.every((campo) => typeof p[campo] === "string"),
  );
}

/** El plan como operación de la ficha, con el lote mínimo. El % de riesgo solo se puede pedir si ya hay saldo. */
export function operacionDe(plan: Plan, decimales: number, loteMinimo: number, saldo: string): Operacion {
  return {
    entrada: plan.entrada.toFixed(decimales),
    stop: plan.stop.toFixed(decimales),
    objetivo: plan.objetivo.toFixed(decimales),
    lote: String(loteMinimo),
    saldo,
    riesgo: saldo ? String(plan.riesgo_pct) : "",
  };
}

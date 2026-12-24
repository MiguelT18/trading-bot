// Comunicación con Nexa: tipos de sus respuestas y cómo pedirlas.
export type Vela = { time: number; open: number; high: number; low: number; close: number };
export type Mercado = { nombre: string; decimales: number; lote_minimo: number; grupo?: string }; // `grupo`: sintéticos.
export type Opciones = { mercados: Mercado[]; temporalidades: string[]; modelos_chat?: string[] };
export type Seleccion = { mercado: string; temporalidad: string };

export async function pedir<T>(url: string, signal?: AbortSignal): Promise<T> {
  const respuesta = await fetch(url, { signal, cache: "no-store" });
  const datos = await respuesta.json().catch(() => null);
  if (!respuesta.ok || !datos) {
    throw new Error(datos?.error ?? "Nexa no responde.");
  }
  return datos as T;
}
import type { Plan } from "./planes";

export type Campo = "entrada" | "stop" | "objetivo";
export type Precios = Partial<Record<Campo, number>>;
// Lo que escribe el usuario, como texto de los campos.
export type Operacion = Record<Campo | "lote" | "saldo" | "riesgo", string>;
export type Ficha = {
  direccion: "compra" | "venta";
  lote: number;
  lote_minimo: number;
  lote_maximo_permitido: number | null;
  perdida: number;
  ganancia: number | null;
  relacion: number | null;
  spread: number;
  swap_noche: number; // Negativo: se cobra.
  lote_por_riesgo: number | null;
  riesgo_usd: number | null; // null sin saldo.
  limite: number | null; // Máximo por operación; null sin saldo.
  avisos: string[];
};

export type Lado = "abajo" | "arriba";
export type Dibujo =
  | { tipo: "zona"; lado: Lado; desde: number; precio: number; toques: number }
  | { tipo: "barrida"; lado: Lado; hora: number; precio: number; nivel: number; toques: number };
export type Tendencia = {
  temporalidad: string;
  direccion: "alcista" | "bajista" | "lateral" | null;
  fuerza: number | null;
};
export type Analisis = { dibujos: Dibujo[]; tendencia: Tendencia[] };
export type Capas = { zonas: boolean; barridas: boolean };

// Chat (E7.4): cada dibujo cita un nivel que Nexa calculó; la interfaz nunca inventa precios.
export type DibujoChat = {
  tipo: "linea" | "zona" | "tendencia" | "flecha" | "velas" | "barrida" | "rango" | "riesgo" | "texto";
  nivel: string;
  precio: number;
  hora: number;
  precio2?: number; // Otro borde, el segundo punto, el extremo o el stop, según el tipo.
  hora2?: number;
  precio3?: number; // El objetivo, en la caja de riesgo.
  lado: Lado;
  etiqueta: string;
};
export type PasoChat = { texto: string; dibujos: DibujoChat[] };
export type RespuestaChat = {
  formato: "json" | "texto";
  pasos: PasoChat[];
  proveedor: string;
  modelo: string;
  de_reserva: boolean;
  en_cache?: boolean; // Repetida: no ha gastado cupo.
  planes: Plan[];
};

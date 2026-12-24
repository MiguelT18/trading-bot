// El historial del chat: lo que manda Nexa y las tres peticiones para consultarlo y cambiarlo.

export const REACCIONES = ["👍", "👎", "❤️"] as const;
export const CITA_MAXIMA = 300;

export type TurnoGuardado = {
  id: string;
  momento: string;
  temporalidad: string;
  pregunta: string;
  cita: string;
  pasos: unknown;
  proveedor: string;
  modelo: string;
  reaccion_pregunta: string;
  reaccion_respuesta: string;
};
export type Conversacion = { id: string; mercado: string; titulo: string; momento: string; turnos: TurnoGuardado[] };

const TEXTOS = ["id", "momento", "temporalidad", "pregunta", "cita", "proveedor", "modelo", "reaccion_pregunta", "reaccion_respuesta"] as const;

export function limpiarHistorial(datos: unknown): Conversacion[] {
  const lista = (datos as { conversaciones?: unknown } | null)?.conversaciones;
  if (!Array.isArray(lista)) return [];
  return lista.filter(
    (c): c is Conversacion =>
      ["id", "mercado", "titulo", "momento"].every((campo) => typeof c?.[campo] === "string") &&
      Array.isArray(c.turnos) &&
      c.turnos.every((t: Record<string, unknown>) => TEXTOS.every((campo) => typeof t?.[campo] === "string")),
  );
}

const UUID = /^[0-9a-f]{8}-([0-9a-f]{4}-){3}[0-9a-f]{12}$/i;
/** El identificador para seguir una conversación; las anteriores a tener uno reciben uno nuevo. */
export const nuevaConversacion = (anterior?: string): string | undefined =>
  anterior && UUID.test(anterior) ? anterior : globalThis.crypto?.randomUUID?.();

/** Cuándo se envió: hoy, solo la hora; otro día, también la fecha abreviada. En la hora de quien lo lee. */
export function cuandoMensaje(momento: string | undefined, ahora = new Date()): string {
  const fecha = new Date(momento ?? "");
  if (Number.isNaN(fecha.getTime())) return "";
  const hora = fecha.toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" });
  if (fecha.toDateString() === ahora.toDateString()) return hora;
  const dia = fecha.toLocaleDateString("es-ES", {
    day: "numeric",
    month: "short",
    ...(fecha.getFullYear() === ahora.getFullYear() ? {} : { year: "numeric" }),
  });
  return `${dia}, ${hora}`;
}

export const citaDe = (texto: string) =>
  texto.length <= CITA_MAXIMA ? texto : `${texto.slice(0, CITA_MAXIMA - 1).trimEnd()}…`;

export async function cambiarHistorial(ruta: "borrar" | "reaccion", cuerpo: unknown): Promise<void> {
  const respuesta = await fetch(`/api/chats/${ruta}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(cuerpo),
  });
  if (!respuesta.ok) throw new Error((await respuesta.json().catch(() => null))?.error ?? "Nexa no responde.");
}

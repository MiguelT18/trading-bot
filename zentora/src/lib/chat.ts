// Lógica del chat sin React: qué se le envía a Nexa y qué se acepta de vuelta (E7.4).
import type { DibujoChat, Operacion, PasoChat, RespuestaChat, Seleccion } from "@/lib/api";

export const PREGUNTA_MAXIMA = 500;
export const AVISO_PRIVACIDAD = "No escribas datos personales: el proveedor gratuito puede usar lo que escribas.";
// Los mismos límites que aplica la API: si la interfaz se pasa, la API rechaza la petición.
const HISTORIAL_MENSAJES = 8;
const HISTORIAL_TEXTO = 1500;
const HISTORIAL_TOTAL = 6000;

export type Mensaje = { rol: "usuario" | "nexa"; texto: string };

const positivo = (texto: string | undefined) => {
  const numero = Number(texto);
  return texto?.trim() && Number.isFinite(numero) && numero > 0 ? numero : undefined;
};

export function recortarHistorial(historial: Mensaje[]): Mensaje[] {
  const reciente = historial.slice(-HISTORIAL_MENSAJES).map(({ rol, texto }) => ({
    rol,
    texto: texto.length > HISTORIAL_TEXTO ? `${texto.slice(0, HISTORIAL_TEXTO - 1)}…` : texto,
  }));
  while (reciente.length > 0 && reciente.reduce((suma, m) => suma + m.texto.length, 0) > HISTORIAL_TOTAL) {
    reciente.shift();
  }
  return reciente;
}

/** Solo lo que la API admite. De la operación van los precios y el lote: nunca el saldo ni el riesgo de la cuenta. */
export function armarPeticion(
  seleccion: Seleccion,
  pregunta: string,
  historial: Mensaje[],
  operacion?: Operacion,
  modelo?: string,
) {
  const entrada = positivo(operacion?.entrada);
  const stop = positivo(operacion?.stop);
  const objetivo = positivo(operacion?.objetivo);
  const lote = positivo(operacion?.lote);
  return {
    mercado: seleccion.mercado,
    temporalidad: seleccion.temporalidad,
    pregunta: pregunta.trim(),
    historial: recortarHistorial(historial),
    ...(modelo ? { modelo } : {}), // Sin modelo, Nexa usa el automático.
    ...(entrada && stop
      ? { operacion: { entrada, stop, ...(objetivo ? { objetivo } : {}), ...(lote ? { lote } : {}) } }
      : {}),
  };
}

const TIPOS = ["linea", "flecha", "texto"];
const numero = (valor: unknown): valor is number => typeof valor === "number" && Number.isFinite(valor);

function dibujoValido(crudo: unknown): crudo is DibujoChat {
  const d = crudo as Record<string, unknown> | null;
  return (
    typeof d === "object" &&
    d !== null &&
    TIPOS.includes(d.tipo as string) &&
    typeof d.nivel === "string" &&
    numero(d.precio) &&
    numero(d.hora) &&
    (d.lado === "abajo" || d.lado === "arriba") &&
    typeof d.etiqueta === "string"
  );
}

/** Acepta solo la forma esperada; null si la respuesta no se puede mostrar. Los dibujos raros se descartan. */
export function limpiarRespuesta(datos: unknown): RespuestaChat | null {
  const r = datos as Record<string, unknown> | null;
  if (typeof r !== "object" || r === null || !Array.isArray(r.pasos) || r.pasos.length === 0) return null;
  const pasos: PasoChat[] = [];
  for (const crudo of r.pasos as Array<Record<string, unknown> | null>) {
    if (typeof crudo !== "object" || crudo === null || typeof crudo.texto !== "string" || !crudo.texto.trim()) {
      return null;
    }
    pasos.push({ texto: crudo.texto, dibujos: Array.isArray(crudo.dibujos) ? crudo.dibujos.filter(dibujoValido) : [] });
  }
  return {
    formato: r.formato === "texto" ? "texto" : "json",
    pasos,
    proveedor: typeof r.proveedor === "string" ? r.proveedor : "",
    modelo: typeof r.modelo === "string" ? r.modelo : "",
    de_reserva: r.de_reserva === true,
  };
}

/** Los dibujos de los pasos que ya se han mostrado. */
export const dibujosHasta = (pasos: PasoChat[], visibles: number): DibujoChat[] =>
  pasos.slice(0, visibles).flatMap((paso) => paso.dibujos);

export const textoDeNexa = (pasos: PasoChat[]) => pasos.map((paso) => paso.texto).join(" ");

/** Lo dictado se añade a lo que ya había escrito, sin pasar del máximo. */
export function unirDictado(escrito: string, oido: string) {
  const nuevo = oido.trim();
  if (!nuevo) return escrito;
  const antes = escrito.trimEnd();
  return (antes ? `${antes} ${nuevo}` : nuevo).slice(0, PREGUNTA_MAXIMA);
}

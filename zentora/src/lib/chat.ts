// Lógica del chat sin React: qué se le envía a Nexa y qué se acepta de vuelta (E7.4).
import type { DibujoChat, Operacion, PasoChat, RespuestaChat, Seleccion } from "@/lib/api";
import type { Punto, TipoTrazo, Trazo } from "@/lib/trazos";

export const PREGUNTA_MAXIMA = 500;
export const AVISO_PRIVACIDAD = "No escribas datos personales.";
// Los mismos límites que aplica la API: si la interfaz se pasa, la API rechaza la petición.
const HISTORIAL_MENSAJES = 8;
const HISTORIAL_TEXTO = 1500;
const HISTORIAL_TOTAL = 6000;
const DIBUJOS_MAXIMOS = 10;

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
  trazos: readonly Trazo[] = [],
  riesgoDeNexa?: string, // El de «Ajustes»; no es el porcentaje de la operación.
  hilo: { conversacion?: string; cita?: string } = {}, // A cuál pertenece y a qué mensaje responde.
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
    ...(riesgoDeNexa ? { riesgo: riesgoDeNexa } : {}),
    ...(hilo.conversacion ? { conversacion: hilo.conversacion } : {}),
    ...(hilo.cita ? { cita: hilo.cita } : {}),
    // Los últimos dibujos del trader, para que Nexa pueda comentarlos.
    ...(trazos.length ? { dibujos: trazos.slice(-DIBUJOS_MAXIMOS).map(({ tipo, puntos }) => ({ tipo, puntos })) } : {}),
    ...(entrada && stop
      ? { operacion: { entrada, stop, ...(objetivo ? { objetivo } : {}), ...(lote ? { lote } : {}) } }
      : {}),
  };
}

const TIPOS = ["linea", "zona", "tendencia", "flecha", "velas", "barrida", "rango", "riesgo", "texto"];
const CON_SEGUNDO = ["zona", "tendencia", "velas", "barrida", "rango", "riesgo"]; // Sin su segundo dato no se pintan.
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
    typeof d.etiqueta === "string" &&
    (!CON_SEGUNDO.includes(d.tipo as string) || numero(d.precio2)) &&
    (d.tipo !== "tendencia" || numero(d.hora2))
  );
}

/** El texto partido por los precios que coinciden con algo dibujado, para poder pulsarlos. */
export function partirPrecios(texto: string, precios: readonly number[], decimales: number) {
  const trozos: { texto: string; precio?: number }[] = [];
  const igual = 10 ** -decimales / 2;
  let desde = 0;
  for (const cifra of texto.matchAll(/\d+(?:[.,]\d+)*/g)) {
    // «46.920,15», «46920.15» o «150.250», que es un precio en yenes o un millar: vale la lectura que esté dibujada.
    const lecturas = [cifra[0].replaceAll(".", "").replace(",", "."), ...(cifra[0].includes(",") ? [] : [cifra[0]])];
    const precio = precios.find((p) => lecturas.some((l) => Math.abs(p - Number(l)) < igual));
    if (precio === undefined) continue;
    if (cifra.index > desde) trozos.push({ texto: texto.slice(desde, cifra.index) });
    trozos.push({ texto: cifra[0], precio });
    desde = cifra.index + cifra[0].length;
  }
  if (desde < texto.length) trozos.push({ texto: texto.slice(desde) });
  return trozos;
}

/** Los que aún no tiene, con los mismos puntos. */
export const sinCopiar = (nuevos: { tipo: TipoTrazo; puntos: Punto[] }[], propios: readonly Trazo[]) =>
  nuevos.filter(
    (n) =>
      !propios.some((t) => t.tipo === n.tipo && t.puntos.every((p, i) => p.hora === n.puntos[i].hora && p.precio === n.puntos[i].precio)),
  );

/** Lo que el trader puede hacer suyo de un paso: líneas, zonas y líneas de tendencia. */
export function copiables(dibujos: readonly DibujoChat[]): { tipo: TipoTrazo; puntos: Punto[] }[] {
  return dibujos.flatMap((d): { tipo: TipoTrazo; puntos: Punto[] }[] => {
    const primero = { hora: d.hora, precio: d.precio };
    if (d.tipo === "linea") return [{ tipo: "horizontal", puntos: [primero] }];
    if (d.tipo === "zona") return [{ tipo: "zona", puntos: [primero, { hora: d.hora, precio: d.precio2! }] }];
    if (d.tipo === "tendencia") return [{ tipo: "tendencia", puntos: [primero, { hora: d.hora2!, precio: d.precio2! }] }];
    return [];
  });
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
    en_cache: r.en_cache === true,
    planes: [], // Los pone quien llama, ya revisados (lib/planes.ts).
  };
}

const NOMBRADA = /(?<![\w.,])(1m|5m|15m|30m|1[Hh]|4[Hh]|1[Dd])(?!\w)|(?<![Dd]entro )\bde (1|5|15|30) ?min(?:utos?)?\b|\bde (1|4) horas?\b/g;

/** La temporalidad de la que habla un paso, para enseñarla; nada si no nombra ninguna o compara varias. */
export function temporalidadDe(texto: string, opciones: readonly string[]): string | undefined {
  const nombradas = new Set(
    [...texto.matchAll(NOMBRADA)].map(([, corta, minutos, horas]) =>
      minutos ? `${minutos}m` : horas ? `${horas}H` : corta.replace(/[hd]$/, (u) => u.toUpperCase()),
    ),
  );
  const [unica] = nombradas;
  return nombradas.size === 1 && opciones.includes(unica) ? unica : undefined;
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

// Próximas publicaciones de EE. UU. que suelen mover los precios: cuáles son y cómo se dice cuándo.
export type Evento = { tipo: string; nombre: string; hora: number };

const DIA_MS = 86_400_000;
const fecha = new Intl.DateTimeFormat("es-ES", { day: "numeric", month: "short", timeZone: "UTC" });
const reloj = new Intl.DateTimeFormat("es-ES", { hour: "2-digit", minute: "2-digit", timeZone: "UTC" });

/** En UTC, como el gráfico: «hoy 13:30 UTC», «mañana 13:30 UTC» o «8 ene, 13:30 UTC». */
export function cuando(hora: number, ahora: number) {
  const momento = new Date(hora * 1000);
  const dias = Math.floor((hora * 1000) / DIA_MS) - Math.floor(ahora / DIA_MS);
  const dia = dias === 0 ? "hoy" : dias === 1 ? "mañana" : `${fecha.format(momento)},`;
  return `${dia} ${reloj.format(momento)} UTC`;
}

/** Dentro de las próximas 24 horas, o recién publicado. */
export const inminente = (evento: Evento, ahora: number) => evento.hora * 1000 - ahora < DIA_MS;

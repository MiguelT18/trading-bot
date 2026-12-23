// Titulares de un mercado: qué se acepta de la API y cuánto hace que salieron.
export type Noticia = { titulo: string; fuente: string; enlace: string; hora: number };

/** Solo lo completo y con enlace https: el enlace viene de un canal de terceros. */
export function limpiarNoticias(datos: unknown): Noticia[] {
  const lista = (datos as { noticias?: unknown })?.noticias;
  if (!Array.isArray(lista)) return [];
  return lista.filter(
    (n): n is Noticia =>
      typeof n?.titulo === "string" &&
      typeof n.fuente === "string" &&
      typeof n.hora === "number" &&
      typeof n.enlace === "string" &&
      n.enlace.startsWith("https://"),
  );
}

export function hace(hora: number, ahora: number) {
  const minutos = Math.max(0, Math.floor((ahora / 1000 - hora) / 60));
  if (minutos < 60) return `hace ${minutos} min`;
  const horas = Math.floor(minutos / 60);
  if (horas < 24) return `hace ${horas} h`;
  const dias = Math.floor(horas / 24);
  return dias === 1 ? "hace 1 día" : `hace ${dias} días`;
}

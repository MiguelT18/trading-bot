// Las conversaciones con Nexa de esta visita, una por persona y mercado: ir a otra página de la app no las borra.
// Solo en memoria: al recargar o cerrar la pestaña se van, y no quedan escritas en el equipo.
const guardadas = new Map<string, unknown>();

export const claveCharla = (usuario: string | undefined, mercado: string | undefined) =>
  usuario && mercado ? `${usuario}/${mercado}` : "";

export const leerCharla = <T>(clave: string) => guardadas.get(clave) as T | undefined;

export function guardarCharla(clave: string, charla: unknown) {
  if (clave) guardadas.set(clave, charla);
}

/** Al cerrar la sesión no queda nada para quien entre después. */
export const olvidarCharlas = () => guardadas.clear();

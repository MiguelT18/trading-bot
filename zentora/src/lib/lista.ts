// El formulario de la lista de espera: lo que se comprueba antes de enviar y el envío (E7.9).
export type Solicitud = { nombre: string; correo: string; web: string };
export type Errores = { nombre?: string; correo?: string };

const FALLO = "No se pudo enviar. Lo que escribiste sigue aquí; vuelve a intentarlo.";

/** Las mismas reglas que el servidor, para avisar junto a cada campo. */
export function validar({ nombre, correo }: Solicitud): Errores {
  const errores: Errores = {};
  if (!nombre.trim()) errores.nombre = "Escribe tu nombre completo.";
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(correo.trim())) errores.correo = "Escribe un correo válido.";
  return errores;
}

/** null si llegó; si no, el aviso que se enseña. */
export async function enviar(solicitud: Solicitud): Promise<string | null> {
  try {
    const respuesta = await fetch("/api/solicitud", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(solicitud),
    });
    if (respuesta.ok) return null;
    const cuerpo = (await respuesta.json()) as { error?: unknown };
    return respuesta.status === 429 && typeof cuerpo.error === "string" ? cuerpo.error : FALLO;
  } catch {
    return FALLO;
  }
}

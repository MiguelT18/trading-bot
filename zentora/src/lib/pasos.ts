// Por qué paso va la explicación de Nexa y qué pasa con sus dibujos (E7.20). Sin React: se prueba sola.
export type Recorrido = {
  paso: number; // Desde 1.
  dibujos: "puestos" | "borrados";
  vuelta: number; // Sube cada vez que se enseña un paso, para que sus dibujos se tracen de nuevo.
};
export type Accion = "anterior" | "siguiente" | "repetir" | "ver" | "borrar" | "deshacer";

export const RECORRIDO: Recorrido = { paso: 1, dibujos: "puestos", vuelta: 0 };

export function recorrer(r: Recorrido, accion: Accion, total: number): Recorrido {
  const alMoverse = "puestos"; // Cambiar de paso vuelve a dibujar.
  switch (accion) {
    case "anterior":
      return r.paso > 1 ? { paso: r.paso - 1, dibujos: alMoverse, vuelta: r.vuelta + 1 } : r;
    case "siguiente":
      return r.paso < total ? { paso: r.paso + 1, dibujos: alMoverse, vuelta: r.vuelta + 1 } : r;
    case "repetir":
      return { paso: 1, dibujos: alMoverse, vuelta: r.vuelta + 1 };
    case "ver": // Al ir al gráfico, el paso se vuelve a enseñar.
      return { ...r, vuelta: r.vuelta + 1 };
    case "borrar":
      return r.dibujos === "puestos" ? { ...r, dibujos: "borrados" } : r;
    case "deshacer":
      return r.dibujos === "borrados" ? { ...r, dibujos: "puestos" } : r; // Mismo paso, mismos dibujos.
  }
}

/** Volver a una respuesta anterior por uno de sus pasos: se enseña con sus dibujos. */
export const abrir = (r: Recorrido, paso: number): Recorrido => ({ paso, dibujos: "puestos", vuelta: r.vuelta + 1 });

type Tecla = { key: string; ctrlKey: boolean; metaKey: boolean; shiftKey: boolean; altKey: boolean; target: unknown };

/** Ctrl+Z (o ⌘Z) fuera de un campo de texto: dentro, deshace lo escrito. */
export function esDeshacer(e: Tecla) {
  if (!(e.ctrlKey || e.metaKey) || e.shiftKey || e.altKey || e.key.toLowerCase() !== "z") return false;
  const destino = e.target as { closest?: (selector: string) => unknown } | null;
  return !destino?.closest?.('input:not([type="checkbox"]):not([type="radio"]), textarea, [contenteditable="true"]');
}

/** Cuánto va trazado un dibujo, de 0 a 1. */
export const avance = (ahora: number, inicio: number, duracion: number) =>
  duracion > 0 ? Math.min(1, Math.max(0, (ahora - inicio) / duracion)) : 1;

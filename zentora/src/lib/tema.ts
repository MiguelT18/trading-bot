// Claro u oscuro. El gráfico pinta en un lienzo: lee los colores de las variables de globals.css.
import { useSyncExternalStore } from "react";

export type Tema = "oscuro" | "claro";
const CLAVE = "zentora-tema"; // La misma que lee app/layout.tsx antes de pintar.
const FONDOS: Record<Tema, string> = { oscuro: "#0b0c10", claro: "#e9ebf1" }; // --fondo, para la barra del navegador.

const puesto = (): Tema => (document.documentElement.dataset.tema === "claro" ? "claro" : "oscuro");

export function ponerTema(tema: Tema) {
  document.documentElement.dataset.tema = tema;
  try {
    localStorage.setItem(CLAVE, tema);
  } catch {
    // Almacén lleno o bloqueado: solo no se recuerda.
  }
  dispatchEvent(new Event(CLAVE));
}

export const colorDelNavegador = (tema: Tema) =>
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", FONDOS[tema]);

function suscribir(avisar: () => void) {
  addEventListener(CLAVE, avisar);
  return () => removeEventListener(CLAVE, avisar);
}

export const useTema = () => useSyncExternalStore(suscribir, puesto, (): Tema => "oscuro");

export const color = (nombre: string) => getComputedStyle(document.documentElement).getPropertyValue(`--${nombre}`).trim();

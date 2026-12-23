// Qué disposición toca: amplia (paneles al lado) o compacta (gráfico a pantalla completa y panel inferior).
import { useSyncExternalStore } from "react";

// La misma consulta que usa globals.css. Un móvil en horizontal no llega al alto mínimo.
const AMPLIA = "(min-width: 64rem) and (min-height: 31.25rem)";

function suscribir(avisar: () => void) {
  const consulta = matchMedia(AMPLIA);
  consulta.addEventListener("change", avisar);
  return () => consulta.removeEventListener("change", avisar);
}

export const useAmplia = () =>
  useSyncExternalStore(suscribir, () => matchMedia(AMPLIA).matches, () => false);

function suscribirRed(avisar: () => void) {
  addEventListener("online", avisar);
  addEventListener("offline", avisar);
  return () => {
    removeEventListener("online", avisar);
    removeEventListener("offline", avisar);
  };
}

export const useConectado = () => useSyncExternalStore(suscribirRed, () => navigator.onLine, () => true);

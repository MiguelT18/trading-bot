// Pinta lo que manda Nexa: las zonas de liquidez como líneas discontinuas y las barridas como flechas.
import {
  createSeriesMarkers,
  LineStyle,
  type IPriceLine,
  type ISeriesApi,
  type UTCTimestamp,
} from "lightweight-charts";

import type { Capas, Dibujo } from "@/lib/api";
import { color } from "@/lib/tema";

export function crearDibujos(serie: ISeriesApi<"Candlestick">) {
  const flechas = createSeriesMarkers(serie, []);
  let zonas: IPriceLine[] = [];
  let ultimo: [Dibujo[], Capas] | undefined; // Para repintar con otros colores.

  const api = {
    repintar: () => ultimo && api.pintar(...ultimo),
    pintar(dibujos: Dibujo[], capas: Capas) {
      ultimo = [dibujos, capas];
      for (const linea of zonas) serie.removePriceLine(linea);
      zonas = dibujos
        .filter((d) => d.tipo === "zona" && capas.zonas)
        .map((d) =>
          serie.createPriceLine({
            price: d.precio,
            title: d.toques > 1 ? `Zona ×${d.toques}` : "Zona",
            color: color("zona"),
            lineWidth: 1,
            lineStyle: LineStyle.SparseDotted,
          }),
        );
      flechas.setMarkers(
        dibujos
          .flatMap((d) => (d.tipo === "barrida" && capas.barridas ? [d] : []))
          .sort((a, b) => a.hora - b.hora)
          .map((d) => ({
            time: d.hora as UTCTimestamp,
            position: d.lado === "abajo" ? ("belowBar" as const) : ("aboveBar" as const),
            shape: d.lado === "abajo" ? ("arrowUp" as const) : ("arrowDown" as const),
            color: color("suave"), // Sin texto: qué es se dice al señalarla (Barridas.tsx).
          })),
      );
    },
  };
  return api;
}

// Pinta lo que manda Nexa: las zonas de liquidez como líneas discontinuas y las barridas como flechas.
import {
  createSeriesMarkers,
  LineStyle,
  type IPriceLine,
  type ISeriesApi,
  type UTCTimestamp,
} from "lightweight-charts";

import type { Capas, Dibujo } from "@/lib/api";

const ZONA = "#b7791f";
const BARRIDA = "#8b5cf6";

export function crearDibujos(serie: ISeriesApi<"Candlestick">) {
  const flechas = createSeriesMarkers(serie, []);
  let zonas: IPriceLine[] = [];

  return {
    pintar(dibujos: Dibujo[], capas: Capas) {
      for (const linea of zonas) serie.removePriceLine(linea);
      zonas = dibujos
        .filter((d) => d.tipo === "zona" && capas.zonas)
        .map((d) =>
          serie.createPriceLine({
            price: d.precio,
            title: d.toques > 1 ? `Zona ×${d.toques}` : "Zona",
            color: ZONA,
            lineWidth: 1,
            lineStyle: LineStyle.Dashed,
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
            color: BARRIDA,
            text: "Barrida",
          })),
      );
    },
  };
}

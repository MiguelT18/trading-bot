// Pinta lo que dibuja el chat: líneas, flechas y textos sobre niveles que Nexa calculó. Se pueden borrar.
import {
  createSeriesMarkers,
  LineStyle,
  type IPriceLine,
  type ISeriesApi,
  type UTCTimestamp,
} from "lightweight-charts";

import type { DibujoChat } from "@/lib/api";
import { color } from "@/lib/tema";

export function crearDibujosChat(serie: ISeriesApi<"Candlestick">) {
  const flechas = createSeriesMarkers(serie, []);
  let lineas: IPriceLine[] = [];

  return {
    pintar(dibujos: DibujoChat[]) {
      for (const linea of lineas) serie.removePriceLine(linea);
      lineas = dibujos
        .filter((d) => d.tipo !== "flecha")
        .map((d) =>
          serie.createPriceLine({
            price: d.precio,
            title: d.etiqueta,
            color: color("acento"),
            lineWidth: 2,
            lineStyle: LineStyle.SparseDotted,
            lineVisible: d.tipo === "linea", // «texto» es solo la nota, sin línea.
          }),
        );
      flechas.setMarkers(
        dibujos
          .filter((d) => d.tipo === "flecha")
          .sort((a, b) => a.hora - b.hora)
          .map((d) => ({
            time: d.hora as UTCTimestamp,
            position: d.lado === "abajo" ? ("belowBar" as const) : ("aboveBar" as const),
            shape: d.lado === "abajo" ? ("arrowUp" as const) : ("arrowDown" as const),
            color: color("acento"),
            text: d.etiqueta,
          })),
      );
    },
    quitar() {
      flechas.detach();
    },
  };
}

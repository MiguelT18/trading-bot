// Líneas de entrada, stop y objetivo sobre el gráfico, que se pueden arrastrar.
import type { IChartApi, IPriceLine, ISeriesApi } from "lightweight-charts";

import type { Campo, Precios } from "@/lib/api";

const ESTILO: Record<Campo, { titulo: string; color: string }> = {
  entrada: { titulo: "Entrada", color: "#2962ff" },
  stop: { titulo: "Stop", color: "#e5484d" },
  objetivo: { titulo: "Objetivo", color: "#1a9a7a" },
};
const CAMPOS = Object.keys(ESTILO) as Campo[];
const MARGEN_PX = 8; // Cuánto se puede fallar al coger una línea.

export function crearLineas(
  grafico: IChartApi,
  serie: ISeriesApi<"Candlestick">,
  contenedor: HTMLElement,
  alArrastrar: (campo: Campo, precio: number) => void,
) {
  const lineas: Partial<Record<Campo, IPriceLine>> = {};
  let cogida: Campo | undefined;

  const altura = (evento: PointerEvent) => evento.clientY - contenedor.getBoundingClientRect().top;
  const cercana = (y: number) =>
    CAMPOS.find((campo) => {
      const linea = lineas[campo];
      const suya = linea && serie.priceToCoordinate(linea.options().price);
      return suya !== null && suya !== undefined && Math.abs(suya - y) <= MARGEN_PX;
    });

  const pulsar = (evento: PointerEvent) => {
    cogida = cercana(altura(evento));
    if (!cogida) return;
    evento.preventDefault();
    contenedor.setPointerCapture(evento.pointerId);
    grafico.applyOptions({ handleScroll: false, handleScale: false });
  };
  const mover = (evento: PointerEvent) => {
    if (!cogida) {
      contenedor.style.cursor = cercana(altura(evento)) ? "ns-resize" : "";
      return;
    }
    const precio = serie.coordinateToPrice(altura(evento));
    if (precio !== null && precio > 0) alArrastrar(cogida, Math.round(precio * 1000) / 1000);
  };
  const soltar = () => {
    if (!cogida) return;
    cogida = undefined;
    grafico.applyOptions({ handleScroll: true, handleScale: true });
  };

  contenedor.addEventListener("pointerdown", pulsar, { capture: true });
  contenedor.addEventListener("pointermove", mover);
  contenedor.addEventListener("pointerup", soltar);
  contenedor.addEventListener("pointercancel", soltar);

  return {
    pintar(precios: Precios | undefined) {
      for (const campo of CAMPOS) {
        const precio = precios?.[campo];
        const linea = lineas[campo];
        if (precio === undefined || !(precio > 0)) {
          if (linea) serie.removePriceLine(linea);
          delete lineas[campo];
        } else if (linea) {
          linea.applyOptions({ price: precio });
        } else {
          const { titulo, color } = ESTILO[campo];
          lineas[campo] = serie.createPriceLine({ price: precio, title: titulo, color, lineWidth: 2 });
        }
      }
    },
    quitar() {
      contenedor.removeEventListener("pointerdown", pulsar, { capture: true });
      contenedor.removeEventListener("pointermove", mover);
      contenedor.removeEventListener("pointerup", soltar);
      contenedor.removeEventListener("pointercancel", soltar);
    },
  };
}

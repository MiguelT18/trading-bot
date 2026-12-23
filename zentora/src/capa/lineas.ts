// Líneas de entrada, stop y objetivo sobre el gráfico, que se pueden arrastrar.
import type { AutoscaleInfo, IChartApi, IPriceLine, ISeriesApi } from "lightweight-charts";

import type { Campo, Precios } from "@/lib/api";
import { color } from "@/lib/tema";

const ESTILO: Record<Campo, { titulo: string; color: string; trazo: number }> = {
  // Trazos distintos (seguido, a puntos, a rayas): no se distinguen solo por el color.
  entrada: { titulo: "Entrada", color: "acento", trazo: 0 },
  stop: { titulo: "Stop", color: "baja", trazo: 1 },
  objetivo: { titulo: "Objetivo", color: "sube", trazo: 2 },
};
const CAMPOS = Object.keys(ESTILO) as Campo[];
const MARGEN_RATON_PX = 8; // Cuánto se puede fallar al coger una línea.
const MARGEN_DEDO_PX = 22; // 44 px de zona táctil.

export type Arrastre = { campo: Campo; x: number; y: number; dedo: boolean };

export function crearLineas(
  grafico: IChartApi,
  serie: ISeriesApi<"Candlestick">,
  contenedor: HTMLElement,
  alArrastrar: (campo: Campo, precio: number) => void,
  alSeguir: (arrastre: Arrastre | undefined) => void,
) {
  const lineas: Partial<Record<Campo, IPriceLine>> = {};
  let cogida: Campo | undefined;
  let precios: number[] = [];
  let escala: AutoscaleInfo | null = null;

  // La escala incluye la operación, para que sus líneas no queden fuera; al arrastrar se congela, o huiría del dedo.
  serie.applyOptions({
    autoscaleInfoProvider: (original: () => AutoscaleInfo | null) => {
      if (cogida && escala) return escala;
      const base = original();
      escala = base?.priceRange
        ? {
            ...base,
            priceRange: {
              minValue: Math.min(base.priceRange.minValue, ...precios),
              maxValue: Math.max(base.priceRange.maxValue, ...precios),
            },
          }
        : base;
      return escala;
    },
  });

  const altura = (evento: PointerEvent) => evento.clientY - contenedor.getBoundingClientRect().top;
  const cercana = (evento: PointerEvent) => {
    const margen = evento.pointerType === "mouse" ? MARGEN_RATON_PX : MARGEN_DEDO_PX;
    const y = altura(evento);
    let mejor: { campo: Campo; distancia: number } | undefined;
    for (const campo of CAMPOS) {
      const linea = lineas[campo];
      const suya = linea ? serie.priceToCoordinate(linea.options().price) : null;
      if (suya === null) continue;
      const distancia = Math.abs(suya - y);
      if (distancia <= margen && (!mejor || distancia < mejor.distancia)) mejor = { campo, distancia };
    }
    return mejor?.campo;
  };
  const seguir = (evento: PointerEvent) =>
    alSeguir(cogida && { campo: cogida, x: evento.clientX, y: evento.clientY, dedo: evento.pointerType !== "mouse" });

  const pulsar = (evento: PointerEvent) => {
    cogida = cercana(evento);
    if (!cogida) return;
    evento.preventDefault();
    contenedor.setPointerCapture(evento.pointerId);
    grafico.applyOptions({ handleScroll: false, handleScale: false });
    seguir(evento);
  };
  const mover = (evento: PointerEvent) => {
    if (!cogida) {
      contenedor.style.cursor = cercana(evento) ? "ns-resize" : "";
      return;
    }
    const precio = serie.coordinateToPrice(altura(evento));
    if (precio !== null && precio > 0) alArrastrar(cogida, precio);
    seguir(evento);
  };
  const soltar = () => {
    if (!cogida) return;
    cogida = undefined;
    alSeguir(undefined);
    grafico.applyOptions({ handleScroll: true, handleScale: true });
  };

  contenedor.addEventListener("pointerdown", pulsar, { capture: true });
  contenedor.addEventListener("pointermove", mover);
  contenedor.addEventListener("pointerup", soltar);
  contenedor.addEventListener("pointercancel", soltar);

  return {
    pintar(nuevos: Precios | undefined) {
      precios = CAMPOS.map((campo) => nuevos?.[campo] ?? 0).filter((valor) => valor > 0);
      for (const campo of CAMPOS) {
        const precio = nuevos?.[campo];
        const linea = lineas[campo];
        if (precio === undefined || !(precio > 0)) {
          if (linea) serie.removePriceLine(linea);
          delete lineas[campo];
        } else if (linea) {
          linea.applyOptions({ price: precio });
        } else {
          const estilo = ESTILO[campo];
          lineas[campo] = serie.createPriceLine({
            price: precio,
            title: estilo.titulo,
            color: color(estilo.color),
            lineStyle: estilo.trazo,
            lineWidth: 2,
          });
        }
      }
    },
    repintar() {
      for (const campo of CAMPOS) lineas[campo]?.applyOptions({ color: color(ESTILO[campo].color) });
    },
    quitar() {
      contenedor.removeEventListener("pointerdown", pulsar, { capture: true });
      contenedor.removeEventListener("pointermove", mover);
      contenedor.removeEventListener("pointerup", soltar);
      contenedor.removeEventListener("pointercancel", soltar);
    },
  };
}

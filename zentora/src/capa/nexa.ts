// Pinta lo que dibuja el chat: líneas, flechas y notas sobre niveles que Nexa calculó, apareciendo trazadas.
import type {
  IChartApiBase,
  ISeriesApi,
  ISeriesPrimitive,
  ISeriesPrimitiveAxisView,
  Time,
} from "lightweight-charts";

import type { DibujoChat, Vela } from "@/lib/api";
import { avance } from "@/lib/pasos";
import { color } from "@/lib/tema";

const TRAZO_MS = 220;
const FUENTE = '600 12px "Figtree Variable", system-ui, sans-serif';

type Pintado = DibujoChat & { inicio: number };
const clave = (d: DibujoChat) => [d.tipo, d.nivel, d.etiqueta, d.hora].join("|");

export function crearDibujosChat(serie: ISeriesApi<"Candlestick">) {
  let grafico: IChartApiBase<Time> | undefined;
  let repintar = () => {};
  let dibujos: Pintado[] = [];
  let eje: ISeriesPrimitiveAxisView[] = [];
  let vueltaPintada = 0;
  let cuadro = 0;

  // Una pastilla con la etiqueta, centrada en (x, y).
  function etiqueta(ctx: CanvasRenderingContext2D, texto: string, x: number, y: number) {
    const ancho = ctx.measureText(texto).width + 12;
    ctx.fillStyle = color("acento");
    ctx.beginPath();
    ctx.roundRect(x - ancho / 2, y - 9, ancho, 18, 4);
    ctx.fill();
    ctx.fillStyle = color("sobre-acento");
    ctx.fillText(texto, x, y + 1);
  }

  // El mismo formato que el resto de la escala.
  const enCifras = (precio: number) =>
    grafico?.options().localization.priceFormatter?.(precio as never) ?? serie.priceFormatter().format(precio);

  function pintarUno(ctx: CanvasRenderingContext2D, d: Pintado, anchura: number, parte: number) {
    const nivel = serie.priceToCoordinate(d.precio);
    ctx.globalAlpha = 1;
    if (d.tipo === "flecha") {
      const x = grafico?.timeScale().timeToCoordinate(d.hora as Time);
      const vela = (serie.data() as readonly Vela[]).find((v) => v.time === d.hora);
      const abajo = d.lado === "abajo";
      const y = vela ? serie.priceToCoordinate(abajo ? vela.low : vela.high) : nivel;
      if (x == null || y === null) return;
      const sentido = abajo ? 1 : -1;
      const punta = y + sentido * (6 + 8 * (1 - parte)); // Llega desde fuera hasta la vela.
      ctx.globalAlpha = parte;
      ctx.fillStyle = color("acento");
      ctx.beginPath();
      ctx.moveTo(x, punta);
      ctx.lineTo(x - 6, punta + sentido * 9);
      ctx.lineTo(x + 6, punta + sentido * 9);
      ctx.fill();
      etiqueta(ctx, d.etiqueta, x, punta + sentido * 20);
      return;
    }
    if (nivel === null) return;
    if (d.tipo === "linea") {
      ctx.strokeStyle = color("acento");
      ctx.lineWidth = 2;
      ctx.setLineDash([3, 5]);
      ctx.beginPath();
      ctx.moveTo(0, nivel);
      ctx.lineTo(anchura * parte, nivel);
      ctx.stroke();
      ctx.setLineDash([]);
    }
    ctx.globalAlpha = parte;
    // A la izquierda: a la derecha están las etiquetas de las zonas y de la operación.
    etiqueta(ctx, d.etiqueta, ctx.measureText(d.etiqueta).width / 2 + 14, nivel);
  }

  const primitiva: ISeriesPrimitive<Time> = {
    attached(puesto) {
      grafico = puesto.chart;
      repintar = puesto.requestUpdate;
    },
    detached() {
      cancelAnimationFrame(cuadro);
    },
    paneViews: () => [
      {
        renderer: () => ({
          draw: (lienzo) =>
            lienzo.useMediaCoordinateSpace(({ context, mediaSize }) => {
              context.save();
              context.font = FUENTE;
              context.textAlign = "center";
              context.textBaseline = "middle";
              const ahora = performance.now();
              for (const d of dibujos) pintarUno(context, d, mediaSize.width, avance(ahora, d.inicio, TRAZO_MS));
              context.restore();
            }),
        }),
      },
    ],
    priceAxisViews: () => eje,
  };
  serie.attachPrimitive(primitiva);

  function animar() {
    repintar();
    if (dibujos.some((d) => avance(performance.now(), d.inicio, TRAZO_MS) < 1)) cuadro = requestAnimationFrame(animar);
  }

  return {
    /** `delPaso`: cuántos dibujos del final son del paso que se enseña. */
    pintar(nuevos: DibujoChat[], vuelta: number, delPaso: number) {
      cancelAnimationFrame(cuadro);
      // En cada vuelta se trazan los del paso; los de los anteriores ya están puestos.
      const otraVuelta = vuelta !== vueltaPintada;
      const antes = new Map(dibujos.map((d) => [clave(d), d.inicio]));
      vueltaPintada = vuelta;
      const quieto = matchMedia("(prefers-reduced-motion: reduce)").matches;
      const ahora = performance.now();
      dibujos = nuevos.map((d, i) => {
        if (otraVuelta) return { ...d, inicio: !quieto && i >= nuevos.length - delPaso ? ahora : -TRAZO_MS };
        return { ...d, inicio: antes.get(clave(d)) ?? -TRAZO_MS }; // Al deshacer vuelven como estaban.
      });
      eje = dibujos
        .filter((d) => d.tipo !== "flecha")
        .map((d) => ({
          coordinate: () => serie.priceToCoordinate(d.precio) ?? -100,
          text: () => enCifras(d.precio),
          textColor: () => color("sobre-acento"),
          backColor: () => color("acento"),
        }));
      animar();
    },
    quitar() {
      cancelAnimationFrame(cuadro);
      serie.detachPrimitive(primitiva);
    },
  };
}

// La capa propia de Zentora sobre Lightweight Charts (E7.15, DEC-069): solo esta carpeta conoce la librería.
import { CandlestickSeries, createChart, type MouseEventParams, type UTCTimestamp } from "lightweight-charts";

import { crearLineas, type Arrastre } from "@/capa/lineas";
import { crearDibujosChat } from "@/capa/nexa";
import { crearTrazos } from "@/capa/trazos";
import { crearDibujos } from "@/capa/zonas";
import type { Campo, Vela } from "@/lib/api";
import { precio as cifra } from "@/lib/formato";
import { color } from "@/lib/tema";

export type { Arrastre };
export type Capa = ReturnType<typeof crearCapa>;
export type Sitio = { x: number; y: number };

const FUENTE = '"Figtree Variable", system-ui, sans-serif';

export function crearCapa(
  contenedor: HTMLElement,
  alArrastrar: (campo: Campo, precio: number) => void,
  alSeguir: (arrastre: Arrastre | undefined) => void,
) {
  const api = createChart(contenedor, {
    autoSize: true,
    layout: { background: { color: color("fondo-grafico") }, textColor: color("suave"), fontSize: 12 },
    grid: { vertLines: { visible: false }, horzLines: { color: color("rejilla") } },
    rightPriceScale: { borderVisible: false },
    timeScale: { timeVisible: true, secondsVisible: false, borderVisible: false, rightOffset: 14 }, // Sitio para «Entrada» y «Objetivo» sin tapar la última vela.
    localization: { locale: "es-ES" },
  });
  // Alcistas huecas y bajistas rellenas: se distinguen sin el color.
  const serie = api.addSeries(CandlestickSeries, {
    upColor: color("fondo-grafico"),
    borderUpColor: color("sube"),
    wickUpColor: color("sube"),
    downColor: color("baja"),
    borderDownColor: color("baja"),
    wickDownColor: color("baja"),
    priceLineColor: color("suave"),
  });
  const lineas = crearLineas(api, serie, contenedor, alArrastrar, alSeguir);
  const zonas = crearDibujos(serie);
  const nexa = crearDibujosChat(serie);
  const trazos = crearTrazos(api, serie, contenedor); // Después de las líneas: ellas cogen primero.
  // El lienzo no se repinta solo cuando llega la tipografía.
  let quitada = false;
  document.fonts.load(`12px ${FUENTE}`).then(() => !quitada && api.applyOptions({ layout: { fontFamily: FUENTE } }));

  const velas = () => serie.data() as unknown as readonly Vela[];

  return {
    lineas,
    zonas,
    nexa,
    trazos,
    velas,
    ponerVelas(nuevas: readonly Vela[]) {
      nexa.olvidarVista();
      serie.setData(nuevas as never);
    },
    actualizarVela(vela: Vela) {
      serie.update({ ...vela, time: vela.time as UTCTimestamp });
    },
    formato(decimales: number) {
      serie.applyOptions({ priceFormat: { type: "price", precision: decimales, minMove: 10 ** -decimales } });
      api.applyOptions({ localization: { priceFormatter: (p: number) => cifra(p, decimales) } });
    },
    /** Dónde cae un precio en una vela, en píxeles; nada si queda fuera de la vista. */
    sitio(hora: number, precio: number): Sitio | undefined {
      const x = api.timeScale().timeToCoordinate(hora as UTCTimestamp);
      const y = serie.priceToCoordinate(precio);
      return x == null || y == null || x < 0 || x > api.timeScale().width() ? undefined : { x, y };
    },
    /** Avisa de dónde está el puntero (al señalar o tocar) y de cada desplazamiento. Devuelve cómo dejar de oírlo. */
    escuchar(alSenalar: (punto: Sitio | undefined) => void, alMoverse: () => void) {
      const puntero = ({ point }: MouseEventParams) => alSenalar(point);
      api.subscribeCrosshairMove(puntero);
      api.subscribeClick(puntero);
      api.timeScale().subscribeVisibleLogicalRangeChange(alMoverse);
      return () => {
        if (quitada) return;
        api.unsubscribeCrosshairMove(puntero);
        api.unsubscribeClick(puntero);
        api.timeScale().unsubscribeVisibleLogicalRangeChange(alMoverse);
      };
    },
    quitar() {
      quitada = true;
      lineas.quitar();
      trazos.quitar();
      api.remove();
    },
  };
}

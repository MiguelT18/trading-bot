// La capa propia de Zentora sobre Lightweight Charts (E7.15, DEC-069): solo esta carpeta conoce la librería.
import { CandlestickSeries, createChart, type MouseEventParams, type UTCTimestamp } from "lightweight-charts";

import { crearAspecto } from "@/capa/aspecto";
import { crearLineas, type Arrastre } from "@/capa/lineas";
import { crearDibujosChat } from "@/capa/nexa";
import { crearTrazos } from "@/capa/trazos";
import { crearDibujos } from "@/capa/zonas";
import type { Campo, Vela } from "@/lib/api";
import type { Aspecto } from "@/lib/aspectos";
import { precio as cifra } from "@/lib/formato";
import { color } from "@/lib/tema";

export type { Arrastre };
export type Capa = ReturnType<typeof crearCapa>;
export type Sitio = { x: number; y: number };

const HUECO = 14; // Velas libres a la derecha: «Entrada» y «Objetivo» no tapan la última.
const FUENTE = '"Figtree Variable", system-ui, sans-serif';

const coloresDelGrafico = () => ({
  layout: { background: { color: color("fondo-grafico") }, textColor: color("suave") },
  grid: { vertLines: { visible: false }, horzLines: { color: color("rejilla") } },
});
export function crearCapa(
  contenedor: HTMLElement,
  alArrastrar: (campo: Campo, precio: number) => void,
  alSeguir: (arrastre: Arrastre | undefined) => void,
) {
  const api = createChart(contenedor, {
    autoSize: true,
    ...coloresDelGrafico(),
    rightPriceScale: { borderVisible: false },
    timeScale: { timeVisible: true, secondsVisible: false, borderVisible: false, rightOffset: HUECO },
    localization: { locale: "es-ES" },
  });
  api.applyOptions({ layout: { fontSize: 12 } });
  const serie = api.addSeries(CandlestickSeries);
  const aspecto = crearAspecto(api, serie);
  aspecto.colorear();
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
    ponerAspecto(nuevo: Aspecto) {
      aspecto.elegir(nuevo);
    },
    /** Al cambiar de tema: el lienzo guarda los colores con los que se creó. */
    repintar() {
      api.applyOptions(coloresDelGrafico());
      aspecto.colorear();
      lineas.repintar();
      zonas.repintar();
    },
    ponerVelas(nuevas: readonly Vela[]) {
      // Vacío es que cambia el mercado o la temporalidad. Quien estiró o arrastró el eje de precios lo dejó fijo, y
      // las velas nuevas quedarían fuera de la vista.
      if (nuevas.length === 0) api.priceScale("right").applyOptions({ autoScale: true });
      const primeras = serie.data().length === 0;
      serie.setData(nuevas as never);
      // Aunque se estuviera mirando el pasado, lo recién elegido se abre en sus últimas velas, con el mismo zoom.
      if (primeras && nuevas.length > 0) api.timeScale().scrollToPosition(HUECO, false);
      aspecto.llenar();
      nexa.otrasVelas();
    },
    actualizarVela(vela: Vela, anterior = false) {
      serie.update({ ...vela, time: vela.time as UTCTimestamp }, anterior);
      aspecto.actualizar(vela, anterior);
    },
    formato(decimales: number) {
      aspecto.formato({ type: "price", precision: decimales, minMove: 10 ** -decimales });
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

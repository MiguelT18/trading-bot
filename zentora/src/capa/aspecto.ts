// El aspecto del precio (E7.35). La serie de velas se queda siempre: de ella cuelgan las líneas, las zonas y los
// dibujos. En barras, línea y área se vuelve transparente y otra serie pinta el precio encima.
import { AreaSeries, BarSeries, LineSeries, type IChartApi, type ISeriesApi, type UTCTimestamp } from "lightweight-charts";

import type { Vela } from "@/lib/api";
import type { Aspecto } from "@/lib/aspectos";
import { color } from "@/lib/tema";

const NADA = "transparent";
// Sin etiqueta ni línea de precio propias: ya las pone la serie de velas.
const DISCRETA = { lastValueVisible: false, priceLineVisible: false } as const;

export function crearAspecto(api: IChartApi, velas: ISeriesApi<"Candlestick">) {
  let elegido: Aspecto = "velas";
  let encima: ISeriesApi<"Bar" | "Line" | "Area"> | undefined;

  const dato = (v: Vela) => {
    const time = v.time as UTCTimestamp;
    return elegido === "barras" ? { ...v, time } : { time, value: v.close };
  };

  const colorear = () => {
    const sube = color("sube");
    const baja = color("baja");
    const oculta = elegido !== "velas" && elegido !== "rellenas";
    velas.applyOptions({
      // Alcistas huecas y bajistas rellenas: se distinguen sin el color. «Rellenas», a elección del trader.
      upColor: oculta ? NADA : elegido === "rellenas" ? sube : color("fondo-grafico"),
      downColor: oculta ? NADA : baja,
      borderUpColor: oculta ? NADA : sube,
      borderDownColor: oculta ? NADA : baja,
      wickUpColor: oculta ? NADA : sube,
      wickDownColor: oculta ? NADA : baja,
      priceLineColor: color("suave"),
    });
    if (elegido === "barras") encima?.applyOptions({ upColor: sube, downColor: baja });
    else if (elegido === "linea") encima?.applyOptions({ color: color("acento") });
    else if (elegido === "area") {
      encima?.applyOptions({ lineColor: color("acento"), topColor: `${color("acento")}55`, bottomColor: `${color("acento")}05` });
    }
  };

  const llenar = () => encima?.setData((velas.data() as unknown as Vela[]).map(dato) as never);

  return {
    colorear,
    llenar,
    actualizar(vela: Vela, anterior: boolean) {
      encima?.update(dato(vela) as never, anterior);
    },
    formato(priceFormat: { type: "price"; precision: number; minMove: number }) {
      velas.applyOptions({ priceFormat });
      encima?.applyOptions({ priceFormat });
    },
    elegir(nuevo: Aspecto) {
      if (nuevo === elegido) return;
      const formato = velas.options().priceFormat;
      if (encima) api.removeSeries(encima);
      elegido = nuevo;
      const opciones = { ...DISCRETA, priceFormat: formato };
      encima =
        nuevo === "barras" ? api.addSeries(BarSeries, opciones)
        : nuevo === "linea" ? api.addSeries(LineSeries, opciones)
        : nuevo === "area" ? api.addSeries(AreaSeries, opciones)
        : undefined;
      colorear();
      llenar();
    },
  };
}

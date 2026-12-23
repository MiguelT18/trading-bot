"use client";

// Qué es cada flecha de barrida: se ve al señalarla con el ratón, al tocarla o al llegar con el teclado.
import type { IChartApi, ISeriesApi, MouseEventParams, UTCTimestamp } from "lightweight-charts";
import { useEffect, useState, type RefObject } from "react";

import type { Dibujo } from "@/lib/api";
import { precio } from "@/lib/formato";

export type Barrida = Extract<Dibujo, { tipo: "barrida" }>;

const RADIO_PX = 22;
const BAJO_LA_VELA_PX = 14; // La flecha queda a esta distancia del extremo de la vela.

export default function Barridas({
  grafico,
  serie,
  barridas,
  decimales,
}: {
  grafico: RefObject<IChartApi | null>;
  serie: RefObject<ISeriesApi<"Candlestick"> | null>;
  barridas: Barrida[];
  decimales: number;
}) {
  const [activa, setActiva] = useState<Barrida>();
  const [, setVista] = useState(0); // Al desplazar o ampliar, las flechas cambian de sitio.

  const punto = (b: Barrida) => {
    const x = grafico.current?.timeScale().timeToCoordinate(b.hora as UTCTimestamp);
    const y = serie.current?.priceToCoordinate(b.precio);
    // Las que quedan fuera de la vista no se enfocan: no se vería cuál es.
    if (x == null || y == null || x < 0 || x > grafico.current!.timeScale().width()) return undefined;
    return { x, y: y + (b.lado === "abajo" ? BAJO_LA_VELA_PX : -BAJO_LA_VELA_PX) };
  };

  useEffect(() => {
    const api = grafico.current;
    if (!api) return;
    const bajoElPuntero = ({ point }: MouseEventParams) =>
      setActiva(
        point &&
          barridas.find((b) => {
            const suyo = punto(b);
            return suyo && Math.hypot(suyo.x - point.x, suyo.y - point.y) <= RADIO_PX;
          }),
      );
    const moverse = () => {
      setActiva(undefined);
      setVista((n) => n + 1);
    };
    api.subscribeCrosshairMove(bajoElPuntero);
    api.subscribeClick(bajoElPuntero);
    api.timeScale().subscribeVisibleLogicalRangeChange(moverse);
    moverse();
    return () => {
      try {
        api.unsubscribeCrosshairMove(bajoElPuntero);
        api.unsubscribeClick(bajoElPuntero);
        api.timeScale().unsubscribeVisibleLogicalRangeChange(moverse);
      } catch {
        // El gráfico ya se había quitado.
      }
    };
    // `punto` solo lee referencias.
  }, [grafico, barridas]);

  const texto = (b: Barrida) =>
    `Barrida ${b.lado === "abajo" ? "por abajo" : "por arriba"}: llegó a ${precio(b.precio, decimales)} ` +
    `y volvió, tras pasar la zona de ${precio(b.nivel, decimales)}.`;
  const sitio = activa && punto(activa);

  return (
    <div className="barridas">
      {barridas.map((b) => {
        const suyo = punto(b);
        return (
          suyo && (
            <button
              key={`${b.lado}-${b.hora}-${b.nivel}`}
              type="button"
              aria-label={texto(b)}
              style={{ left: suyo.x, top: suyo.y }}
              onFocus={() => setActiva(b)}
              onBlur={() => setActiva(undefined)}
              onKeyDown={(e) => e.key === "Escape" && setActiva(undefined)}
            />
          )
        );
      })}
      {activa && sitio && (
        <p
          role="tooltip"
          className="ayuda"
          style={{ left: sitio.x, top: sitio.y, translate: `${sitio.x < 130 ? "0" : "-50%"} ${activa.lado === "abajo" ? "calc(-100% - 20px)" : "20px"}` }}
        >
          {texto(activa)}
        </p>
      )}
    </div>
  );
}

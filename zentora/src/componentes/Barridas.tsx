"use client";

// Qué es cada flecha de barrida: se ve al señalarla con el ratón, al tocarla o al llegar con el teclado.
import { useEffect, useState, type RefObject } from "react";

import type { Capa } from "@/capa/grafico";
import type { Dibujo } from "@/lib/api";
import { precio } from "@/lib/formato";

export type Barrida = Extract<Dibujo, { tipo: "barrida" }>;

const RADIO_PX = 22;
const BAJO_LA_VELA_PX = 14; // La flecha queda a esta distancia del extremo de la vela.

export default function Barridas({
  capa,
  barridas,
  decimales,
}: {
  capa: RefObject<Capa | null>;
  barridas: Barrida[];
  decimales: number;
}) {
  const [activa, setActiva] = useState<Barrida>();
  const [, setVista] = useState(0); // Al desplazar o ampliar, las flechas cambian de sitio.

  const punto = (b: Barrida) => {
    // Las que quedan fuera de la vista no se enfocan: no se vería cuál es.
    const suyo = capa.current?.sitio(b.hora, b.precio);
    return suyo && { x: suyo.x, y: suyo.y + (b.lado === "abajo" ? BAJO_LA_VELA_PX : -BAJO_LA_VELA_PX) };
  };

  useEffect(() => {
    const dejar = capa.current?.escuchar(
      (puntero) =>
        setActiva(
          puntero &&
            barridas.find((b) => {
              const suyo = punto(b);
              return suyo && Math.hypot(suyo.x - puntero.x, suyo.y - puntero.y) <= RADIO_PX;
            }),
        ),
      () => {
        setActiva(undefined);
        setVista((n) => n + 1);
      },
    );
    setActiva(undefined);
    setVista((n) => n + 1);
    return dejar;
    // `punto` solo lee referencias.
  }, [capa, barridas]);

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

"use client";

import type { ISeriesApi } from "lightweight-charts";
import { useEffect, useRef, useState, type RefObject } from "react";

import { crearDibujos } from "@/componentes/dibujos";
import { pedir, type Analisis as Datos, type Capas, type Seleccion, type Tendencia } from "@/lib/api";

// Más lento que las velas: cada petición puede costar tres a Deriv.
const REFRESCO_MS = 30000;

const resumen = ({ temporalidad, direccion, fuerza }: Tendencia) =>
  direccion
    ? `${temporalidad} ${direccion} (${fuerza!.toLocaleString("es", { signDisplay: "exceptZero" })})`
    : `${temporalidad} sin datos`;

export default function Analisis({
  seleccion,
  serie,
}: {
  seleccion: Seleccion | undefined;
  serie: RefObject<ISeriesApi<"Candlestick"> | null>;
}) {
  const [datos, setDatos] = useState<Datos>();
  const [capas, setCapas] = useState<Capas>({ zonas: true, barridas: true });
  const dibujos = useRef<ReturnType<typeof crearDibujos>>(null);

  useEffect(() => {
    setDatos(undefined); // Nunca se dejan los dibujos de otro índice o temporalidad.
    if (!seleccion) return;
    let espera: ReturnType<typeof setTimeout>;
    const control = new AbortController();
    const actualizar = async () => {
      try {
        const nuevos = await pedir<Datos>(`/api/dibujos?${new URLSearchParams(seleccion)}`, control.signal);
        if (control.signal.aborted) return;
        setDatos(nuevos);
      } catch {
        if (control.signal.aborted) return;
        setDatos(undefined); // El estado del gráfico ya dice que Nexa o Deriv no responden.
      }
      espera = setTimeout(actualizar, REFRESCO_MS);
    };
    actualizar();
    return () => {
      control.abort();
      clearTimeout(espera);
    };
  }, [seleccion]);

  // El efecto del gráfico (en el padre) crea la serie después de montar este componente.
  useEffect(() => {
    if (!serie.current) return;
    dibujos.current ??= crearDibujos(serie.current);
    dibujos.current.pintar(datos?.dibujos ?? [], capas);
  }, [datos, capas, serie]);

  const casilla = (clave: keyof Capas, etiqueta: string) => (
    <label>
      <input
        type="checkbox"
        checked={capas[clave]}
        onChange={(e) => setCapas({ ...capas, [clave]: e.target.checked })}
      />{" "}
      {etiqueta}
    </label>
  );

  return (
    <div className="analisis">
      {casilla("zonas", "Zonas")}
      {casilla("barridas", "Barridas")}
      <span>Tendencia: {datos ? datos.tendencia.map(resumen).join(" · ") : "…"}</span>
      <small>
        Describe lo ocurrido, no predice. Medido solo en BOOM500: la probabilidad de spike no cambió cerca de zonas
        bajo el precio ni tras barridas de 15m bajo mínimos; lo demás, también en los CRASH, no se ha medido. Ajustes
        hechos con BOOM500.
      </small>
    </div>
  );
}

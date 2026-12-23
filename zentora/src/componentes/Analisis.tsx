"use client";

// Lo que Nexa marca en el gráfico: se pide aquí, se pinta y se explica en el botón «Capas».
import type { ISeriesApi } from "lightweight-charts";
import { ArrowUpDown, Layers, Minus } from "lucide-react";
import { useEffect, useMemo, useRef, useState, type RefObject } from "react";
import { Button, Dialog, DialogTrigger, Popover, Switch } from "react-aria-components";

import { crearDibujos } from "@/componentes/dibujos";
import { pedir, type Analisis as Datos, type Capas, type Seleccion, type Tendencia } from "@/lib/api";
import { siNo, useGuardado } from "@/lib/guardado";

// Más lento que las velas: cada petición puede costar tres a Deriv.
const REFRESCO_MS = 30000;

const resumen = ({ temporalidad, direccion, fuerza }: Tendencia) =>
  direccion
    ? `${temporalidad} ${direccion} (${fuerza!.toLocaleString("es", { signDisplay: "exceptZero" })})`
    : `${temporalidad} sin datos`;

export function useAnalisis(seleccion: Seleccion | undefined, serie: RefObject<ISeriesApi<"Candlestick"> | null>) {
  const [datos, setDatos] = useState<Datos>();
  const [fallo, setFallo] = useState(false);
  const [capas, setCapas] = useGuardado<Capas>("zentora-capas", { zonas: true, barridas: true }, (c) => {
    const { zonas, barridas } = c as Partial<Capas>;
    return siNo(zonas) && siNo(barridas);
  });
  const dibujos = useRef<{ serie: ISeriesApi<"Candlestick">; capa: ReturnType<typeof crearDibujos> }>(null);

  useEffect(() => {
    setDatos(undefined); // Nunca se dejan los dibujos de otro mercado o temporalidad.
    setFallo(false);
    if (!seleccion) return;
    let espera: ReturnType<typeof setTimeout>;
    const control = new AbortController();
    const actualizar = async () => {
      try {
        const nuevos = await pedir<Datos>(`/api/dibujos?${new URLSearchParams(seleccion)}`, control.signal);
        if (control.signal.aborted) return;
        setDatos(nuevos);
        setFallo(false);
      } catch {
        if (control.signal.aborted) return;
        setDatos(undefined);
        setFallo(true);
      }
      espera = setTimeout(actualizar, REFRESCO_MS);
    };
    actualizar();
    return () => {
      control.abort();
      clearTimeout(espera);
    };
  }, [seleccion]);

  useEffect(() => {
    if (!serie.current) return;
    // Si el gráfico se ha vuelto a crear, la capa anterior apunta a una serie que ya no está.
    if (dibujos.current?.serie !== serie.current) dibujos.current = { serie: serie.current, capa: crearDibujos(serie.current) };
    dibujos.current.capa.pintar(datos?.dibujos ?? [], capas);
  }, [datos, capas, serie]);

  const tendencia = datos ? datos.tendencia.map(resumen).join(" · ") : fallo ? "sin datos" : "calculando…";
  const barridas = useMemo(
    () => (capas.barridas ? (datos?.dibujos ?? []).flatMap((d) => (d.tipo === "barrida" ? [d] : [])) : []),
    [datos, capas.barridas],
  );
  return { tendencia: `Tendencia: ${tendencia}`, barridas, capas, setCapas };
}

export function BotonCapas({ tendencia, capas, setCapas }: ReturnType<typeof useAnalisis>) {
  const interruptor = (clave: keyof Capas, etiqueta: string) => (
    <Switch className="interruptor" isSelected={capas[clave]} onChange={(si) => setCapas({ ...capas, [clave]: si })}>
      <span className="riel" aria-hidden />
      {etiqueta}
    </Switch>
  );

  return (
    <DialogTrigger>
      <Button className="control">
        <Layers size={16} aria-hidden />
        <span className="texto-capas">Capas</span>
      </Button>
      <Popover className="flotante capas" placement="bottom end">
        <Dialog aria-label="Capas y leyenda">
          {interruptor("zonas", "Zonas")}
          {interruptor("barridas", "Barridas")}
          <ul className="leyenda">
            <li>
              <Minus size={16} className="de-zona" aria-hidden />
              <span>
                Zona: nivel donde se supone que hay órdenes acumuladas. <strong>No es un punto de entrada:</strong> no la
                tomes como señal para abrir una operación.
              </span>
            </li>
            <li>
              <ArrowUpDown size={16} aria-hidden />
              Barrida (flecha): el precio pasó una zona y volvió. Señálala para ver su precio.
            </li>
          </ul>
          <p>{tendencia}</p>
          <p className="suave">
            Describe lo ocurrido, no predice. Los ajustes de tendencia y de zonas no se han comprobado en estos mercados.
          </p>
          <p className="suave">Horas en UTC. Nexa no predice entradas. Zentora no opera.</p>
        </Dialog>
      </Popover>
    </DialogTrigger>
  );
}

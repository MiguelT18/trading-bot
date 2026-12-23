"use client";

// Lo que Nexa marca en el gráfico: se pide aquí, se pinta y se explica en el botón «Capas».
import type { ISeriesApi } from "lightweight-charts";
import {
  AlignJustify,
  ArrowUpDown,
  CircleHelp,
  Eye,
  EyeOff,
  Layers,
  MoveRight,
  TrendingDown,
  TrendingUp,
} from "lucide-react";
import { useEffect, useMemo, useRef, useState, type RefObject } from "react";
import { Button, Dialog, DialogTrigger, Popover, Switch } from "react-aria-components";

import Ayuda from "@/componentes/Ayuda";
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
  return { tendencia: `Tendencia: ${tendencia}`, tendencias: datos?.tendencia, barridas, capas, setCapas };
}

const FLECHAS = { alcista: TrendingUp, bajista: TrendingDown, lateral: MoveRight };

const CAPAS = [
  {
    clave: "zonas",
    nombre: "Zonas",
    nota: "No son entradas",
    Icono: AlignJustify,
    muestra: <span className="muestra de-zona" aria-hidden />,
    ayuda: (
      <>
        Nivel donde se supone que hay órdenes acumuladas. <strong>No es un punto de entrada:</strong> no la tomes como
        señal para abrir una operación.
      </>
    ),
  },
  {
    clave: "barridas",
    nombre: "Barridas",
    nota: "Flechas",
    Icono: ArrowUpDown,
    muestra: (
      <span className="muestra" aria-hidden>
        ▲▼
      </span>
    ),
    ayuda: "El precio pasó una zona y volvió. Señala o toca la flecha para ver su precio.",
  },
] as const;

export function BotonCapas({ tendencia, tendencias, capas, setCapas }: ReturnType<typeof useAnalisis>) {
  const algunaVisible = capas.zonas || capas.barridas;

  return (
    <DialogTrigger>
      <Button className="control">
        <Layers size={16} aria-hidden />
        <span className="texto-capas">Capas</span>
      </Button>
      <Popover className="flotante capas" placement="bottom end">
        <Dialog aria-label="Capas y leyenda">
          <div className="grupo-titulo">
            <h2>En el gráfico</h2>
            <Button className="discreto" onPress={() => setCapas({ zonas: !algunaVisible, barridas: !algunaVisible })}>
              {algunaVisible ? <EyeOff size={16} aria-hidden /> : <Eye size={16} aria-hidden />}
              {algunaVisible ? "Ocultar todas" : "Mostrar todas"}
            </Button>
          </div>
          {CAPAS.map(({ clave, nombre, nota, Icono, muestra, ayuda }) => (
            <div key={clave} className="fila capa">
              <Icono size={16} aria-hidden />
              {muestra}
              <span className="nombre">
                {nombre}
                <small>{nota}</small>
              </span>
              <Ayuda nombre={`Qué son las ${nombre.toLowerCase()}`}>{ayuda}</Ayuda>
              <Switch
                className="interruptor"
                aria-label={nombre}
                isSelected={capas[clave]}
                onChange={(si) => setCapas({ ...capas, [clave]: si })}
              >
                <span className="riel" aria-hidden />
              </Switch>
            </div>
          ))}
          <div className="fila grupo-titulo">
            <h2>Tendencia</h2>
            <Ayuda nombre="Qué es la tendencia">
              Fuerza del movimiento en cada temporalidad: describe lo ocurrido, no predice. Los ajustes de tendencia y de
              zonas no se han comprobado en estos mercados.
            </Ayuda>
          </div>
          {tendencias ? (
            <ul className="tendencias">
              {tendencias.map(({ temporalidad, direccion, fuerza }) => {
                const Flecha = direccion ? FLECHAS[direccion] : CircleHelp;
                return (
                  <li key={temporalidad}>
                    <Flecha size={16} aria-hidden />
                    <strong>{temporalidad}</strong>
                    {direccion ?? "sin datos"}
                    {direccion && <span className="suave">{fuerza!.toLocaleString("es", { signDisplay: "exceptZero" })}</span>}
                  </li>
                );
              })}
            </ul>
          ) : (
            <p className="suave">{tendencia}</p>
          )}
          <p className="suave">Horas en UTC. Nexa no predice entradas. Zentora no opera.</p>
        </Dialog>
      </Popover>
    </DialogTrigger>
  );
}

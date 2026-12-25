"use client";

// Lo que Nexa marca en el gráfico: se pide aquí, se pinta y se explica en «Ajustes».
import { AlignJustify, ArrowUpDown, Check, Eye, EyeOff } from "lucide-react";
import { useEffect, useMemo, useState, type RefObject } from "react";
import { Button, ToggleButton } from "react-aria-components";

import Ayuda from "@/componentes/Ayuda";
import type { Capa } from "@/capa/grafico";
import { pedir, type Analisis as Datos, type Capas, type Seleccion, type Tendencia } from "@/lib/api";
import { siNo, useGuardado } from "@/lib/guardado";

// Más lento que las velas: cada petición puede costar tres a Deriv.
const REFRESCO_MS = 30000;

const resumen = ({ temporalidad, direccion, fuerza }: Tendencia) =>
  direccion
    ? `${temporalidad} ${direccion} (${fuerza!.toLocaleString("es", { signDisplay: "exceptZero" })})`
    : `${temporalidad} sin datos`;

export function useAnalisis(seleccion: Seleccion | undefined, capa: RefObject<Capa | null>) {
  const [datos, setDatos] = useState<Datos>();
  const [fallo, setFallo] = useState(false);
  const [capas, setCapas] = useGuardado<Capas>("zentora-capas", { zonas: true, barridas: true }, (c) => {
    const { zonas, barridas } = c as Partial<Capas>;
    return siNo(zonas) && siNo(barridas);
  });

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
    capa.current?.zonas.pintar(datos?.dibujos ?? [], capas);
  }, [datos, capas, capa]);

  const tendencia = datos ? datos.tendencia.map(resumen).join(" · ") : fallo ? "sin datos" : "calculando…";
  const barridas = useMemo(
    () => (capas.barridas ? (datos?.dibujos ?? []).flatMap((d) => (d.tipo === "barrida" ? [d] : [])) : []),
    [datos, capas.barridas],
  );
  return { tendencia: `Tendencia: ${tendencia}`, barridas, capas, setCapas };
}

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
        señal para abrir una operación. Estas zonas no se han comprobado en estos mercados.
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

export function AjusteCapas({ capas, setCapas }: Pick<ReturnType<typeof useAnalisis>, "capas" | "setCapas">) {
  const algunaVisible = capas.zonas || capas.barridas;

  return (
    <>
      <div className="seccion-cabecera">
        <h3 className="seccion-titulo">En el gráfico</h3>
        <Button className="discreto" onPress={() => setCapas({ zonas: !algunaVisible, barridas: !algunaVisible })}>
          {algunaVisible ? <EyeOff size={16} aria-hidden /> : <Eye size={16} aria-hidden />}
          {algunaVisible ? "Ocultar todas" : "Mostrar todas"}
        </Button>
      </div>
      <div className="rejilla dos">
        {CAPAS.map(({ clave, nombre, nota, Icono, muestra, ayuda }) => (
          <div key={clave} className="capa">
            {/* La tarjeta entera activa o quita la capa; se distingue por el borde y la marca, no solo el color. */}
            <ToggleButton
              className="tarjeta"
              aria-label={`${nombre}. ${nota}`}
              isSelected={capas[clave]}
              onChange={(si) => setCapas({ ...capas, [clave]: si })}
            >
              {capas[clave] ? <Check className="marca" size={16} aria-hidden /> : <EyeOff className="marca" size={16} aria-hidden />}
              <span className="dibujo">
                <Icono size={22} aria-hidden />
                {muestra}
              </span>
              <strong>{nombre}</strong>
              <small>{nota}</small>
            </ToggleButton>
            <Ayuda nombre={`Qué son las ${nombre.toLowerCase()}`}>{ayuda}</Ayuda>
          </div>
        ))}
      </div>
      <p className="suave">Horas en UTC. Nexa no predice entradas. Zentora no opera.</p>
    </>
  );
}

"use client";

import { CandlestickSeries, createChart, type ISeriesApi } from "lightweight-charts";
import { useEffect, useRef, useState } from "react";

import { pedir, type Opciones, type Seleccion, type Vela } from "@/lib/api";

const REFRESCO_MS = 5000;

function colores() {
  const estilo = getComputedStyle(document.documentElement);
  const color = (nombre: string) => estilo.getPropertyValue(nombre).trim();
  return {
    layout: { background: { color: color("--fondo") }, textColor: color("--suave") },
    grid: { vertLines: { color: color("--linea") }, horzLines: { color: color("--linea") } },
  };
}

export default function Grafico() {
  const contenedor = useRef<HTMLElement>(null);
  const serie = useRef<ISeriesApi<"Candlestick">>(null);
  const [opciones, setOpciones] = useState<Opciones>();
  const [seleccion, setSeleccion] = useState<Seleccion>();
  const [estado, setEstado] = useState("Cargando…");

  useEffect(() => {
    const grafico = createChart(contenedor.current!, {
      autoSize: true,
      timeScale: { timeVisible: true, secondsVisible: false },
      ...colores(),
    });
    serie.current = grafico.addSeries(CandlestickSeries, {
      priceFormat: { type: "price", precision: 3, minMove: 0.001 },
    });
    const oscuro = matchMedia("(prefers-color-scheme: dark)");
    const repintar = () => grafico.applyOptions(colores());
    oscuro.addEventListener("change", repintar);
    return () => {
      oscuro.removeEventListener("change", repintar);
      serie.current = null;
      grafico.remove();
    };
  }, []);

  // Las opciones se piden hasta que el servicio de Python esté arriba.
  useEffect(() => {
    let espera: ReturnType<typeof setTimeout>;
    const control = new AbortController();
    const cargar = async () => {
      try {
        const nuevas = await pedir<Opciones>("/api/opciones", control.signal);
        const [antes, marco] = JSON.parse(localStorage.getItem("zentora") ?? "[]");
        setOpciones(nuevas);
        setSeleccion({
          indice: nuevas.indices.includes(antes) ? antes : "BOOM500",
          temporalidad: nuevas.temporalidades.includes(marco) ? marco : "15m",
        });
      } catch (error) {
        if (control.signal.aborted) return;
        setEstado(`Sin datos: ${(error as Error).message} Reintentando…`);
        espera = setTimeout(cargar, REFRESCO_MS);
      }
    };
    cargar();
    return () => {
      control.abort();
      clearTimeout(espera);
    };
  }, []);

  useEffect(() => {
    if (!seleccion) return;
    let espera: ReturnType<typeof setTimeout>;
    let cargada = false;
    const control = new AbortController(); // Al cambiar de selección se descarta lo anterior.
    serie.current?.setData([]);
    setEstado("Cargando…");
    localStorage.setItem("zentora", JSON.stringify([seleccion.indice, seleccion.temporalidad]));

    const actualizar = async () => {
      try {
        const { velas } = await pedir<{ velas: Vela[] }>(
          `/api/velas?${new URLSearchParams(seleccion)}`,
          control.signal,
        );
        if (control.signal.aborted || !serie.current) return;
        if (cargada) {
          // Solo las nuevas: así no se pierde el zoom ni el desplazamiento del usuario.
          const ultima = (serie.current.data().at(-1)?.time ?? 0) as number;
          for (const vela of velas) if (vela.time >= ultima) serie.current.update(vela);
        } else {
          serie.current.setData(velas);
          cargada = true;
        }
        setEstado(`Actualizado a las ${new Date().toLocaleTimeString("es")}`);
      } catch (error) {
        if (control.signal.aborted) return;
        setEstado(`Sin datos: ${(error as Error).message} Reintentando…`);
      }
      espera = setTimeout(actualizar, REFRESCO_MS);
    };
    actualizar();
    return () => {
      control.abort();
      clearTimeout(espera);
    };
  }, [seleccion]);

  const selector = (etiqueta: string, clave: keyof Seleccion, valores: string[] = []) => (
    <label>
      {etiqueta}{" "}
      <select
        value={seleccion?.[clave] ?? ""}
        onChange={(e) => seleccion && setSeleccion({ ...seleccion, [clave]: e.target.value })}
      >
        {valores.map((valor) => (
          <option key={valor}>{valor}</option>
        ))}
      </select>
    </label>
  );

  return (
    <div className="pantalla">
      <header>
        <h1>Zentora</h1>
        {selector("Índice", "indice", opciones?.indices)}
        {selector("Temporalidad", "temporalidad", opciones?.temporalidades)}
        <p role="status">{estado}</p>
      </header>
      <main ref={contenedor} aria-label="Gráfico de velas. Horas en UTC." />
      <footer>Horas en UTC. Nexa no predice entradas. Zentora no opera.</footer>
    </div>
  );
}

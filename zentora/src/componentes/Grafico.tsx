"use client";

import { CandlestickSeries, createChart, type ISeriesApi } from "lightweight-charts";
import { useEffect, useRef, useState } from "react";

import Ajustes, { AUTOMATICO } from "@/componentes/Ajustes";
import Analisis from "@/componentes/Analisis";
import Chat from "@/componentes/Chat";
import FichaRiesgo from "@/componentes/FichaRiesgo";
import { crearLineas } from "@/componentes/lineas";
import { pedir, type Operacion, type Opciones, type Seleccion, type Vela } from "@/lib/api";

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
  const [operacion, setOperacion] = useState<Operacion>();
  const [pestana, setPestana] = useState<"chat" | "ficha" | "ajustes">("ficha");
  const [modelo, setModelo] = useState(AUTOMATICO);
  const lineas = useRef<ReturnType<typeof crearLineas>>(null);
  const mercado = opciones?.mercados.find((m) => m.nombre === seleccion?.mercado);
  const decimales = useRef(2); // Para las líneas, que se crean una sola vez.

  useEffect(() => {
    const grafico = createChart(contenedor.current!, {
      autoSize: true,
      timeScale: { timeVisible: true, secondsVisible: false },
      ...colores(),
    });
    serie.current = grafico.addSeries(CandlestickSeries);
    lineas.current = crearLineas(grafico, serie.current, contenedor.current!, (campo, precio) =>
      setOperacion((antes) => antes && { ...antes, [campo]: precio.toFixed(decimales.current) }),
    );
    const oscuro = matchMedia("(prefers-color-scheme: dark)");
    const repintar = () => grafico.applyOptions(colores());
    oscuro.addEventListener("change", repintar);
    return () => {
      oscuro.removeEventListener("change", repintar);
      lineas.current?.quitar();
      lineas.current = null;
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
        const nombres = nuevas.mercados.map((m) => m.nombre);
        setOpciones(nuevas);
        const guardado = localStorage.getItem("zentora-modelo") ?? AUTOMATICO;
        setModelo(nuevas.modelos_chat?.includes(guardado) ? guardado : AUTOMATICO); // Solo los de config.yaml.
        setSeleccion({
          mercado: nombres.includes(antes) ? antes : nombres[0],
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
    localStorage.setItem("zentora", JSON.stringify([seleccion.mercado, seleccion.temporalidad]));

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

  useEffect(() => {
    if (!mercado) return;
    decimales.current = mercado.decimales;
    serie.current?.applyOptions({
      priceFormat: { type: "price", precision: mercado.decimales, minMove: 10 ** -mercado.decimales },
    });
  }, [mercado]);

  useEffect(() => {
    lineas.current?.pintar(
      operacion && {
        entrada: Number(operacion.entrada),
        stop: Number(operacion.stop),
        objetivo: Number(operacion.objetivo),
      },
    );
  }, [operacion]);

  // Los precios de un mercado no sirven en otro.
  useEffect(() => setOperacion(undefined), [seleccion?.mercado]);

  // Punto de partida: compra al último precio, con el stop a dos velas típicas y el objetivo al doble.
  function colocar() {
    const velas = ((serie.current?.data() ?? []) as Vela[]).slice(-50);
    const ultima = velas.at(-1);
    if (!ultima || !mercado) return;
    const rangos = velas.map((v) => v.high - v.low).sort((a, b) => a - b);
    const distancia = 2 * rangos[Math.floor(rangos.length / 2)];
    const precio = (valor: number) => valor.toFixed(mercado.decimales);
    setOperacion({
      entrada: precio(ultima.close),
      stop: precio(ultima.close - distancia),
      objetivo: precio(ultima.close + 2 * distancia),
      lote: String(mercado.lote_minimo),
      saldo: "",
      riesgo: "",
    });
  }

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
        {selector("Mercado", "mercado", opciones?.mercados.map((m) => m.nombre))}
        {selector("Temporalidad", "temporalidad", opciones?.temporalidades)}
        <p role="status">{estado}</p>
      </header>
      <Analisis seleccion={seleccion} serie={serie} />
      <div className="zona">
        <main ref={contenedor} aria-label="Gráfico de velas. Horas en UTC." />
        <div className="lateral">
          <div role="tablist" aria-label="Panel lateral" className="pestanas">
            {(["ficha", "chat", "ajustes"] as const).map((clave) => (
              <button
                key={clave}
                type="button"
                role="tab"
                id={`pestana-${clave}`}
                aria-selected={pestana === clave}
                aria-controls={`panel-${clave}`}
                onClick={() => setPestana(clave)}
              >
                {{ chat: "Chat con Nexa", ficha: "Mi operación", ajustes: "Ajustes" }[clave]}
              </button>
            ))}
          </div>
          {/* Los dos paneles siguen montados: al cambiar de pestaña no se pierde la conversación ni la operación. */}
          <div role="tabpanel" id="panel-ficha" aria-labelledby="pestana-ficha" hidden={pestana !== "ficha"}>
            <FichaRiesgo
              mercado={seleccion?.mercado ?? ""}
              operacion={operacion}
              alCambiar={setOperacion}
              alColocar={colocar}
            />
          </div>
          <div role="tabpanel" id="panel-chat" aria-labelledby="pestana-chat" hidden={pestana !== "chat"}>
            <Chat seleccion={seleccion} operacion={operacion} modelo={modelo} serie={serie} />
          </div>
          <div role="tabpanel" id="panel-ajustes" aria-labelledby="pestana-ajustes" hidden={pestana !== "ajustes"}>
            <Ajustes
              modelos={opciones?.modelos_chat ?? []}
              modelo={modelo}
              alElegir={(nuevo) => {
                setModelo(nuevo);
                localStorage.setItem("zentora-modelo", nuevo);
              }}
            />
          </div>
        </div>
      </div>
      <footer>Horas en UTC. Nexa no predice entradas. Zentora no opera.</footer>
    </div>
  );
}

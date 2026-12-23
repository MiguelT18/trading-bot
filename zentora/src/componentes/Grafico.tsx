"use client";

import { CandlestickSeries, createChart, type IChartApi, type ISeriesApi } from "lightweight-charts";
import { CircleAlert, LoaderCircle, WifiOff } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Button, I18nProvider, ToggleButton, ToggleButtonGroup } from "react-aria-components";

import Ajustes, { AUTOMATICO } from "@/componentes/Ajustes";
import { BotonCapas, useAnalisis } from "@/componentes/Analisis";
import Barridas from "@/componentes/Barridas";
import Chat from "@/componentes/Chat";
import { Ganas, Pierdes } from "@/componentes/Cifras";
import ConfirmarQuitar, { Quitada } from "@/componentes/Quitar";
import FichaRiesgo from "@/componentes/FichaRiesgo";
import { crearLineas, type Arrastre } from "@/componentes/lineas";
import Panel, { type Pestana } from "@/componentes/Panel";
import Selector from "@/componentes/Selector";
import { pedir, type Operacion, type Opciones, type Seleccion, type Vela } from "@/lib/api";
import { useAmplia, useConectado } from "@/lib/disposicion";
import { useFicha } from "@/lib/ficha";
import { siNo, useGuardado } from "@/lib/guardado";
import { describirOperacion, precio as cifra } from "@/lib/formato";
import { color } from "@/lib/tema";

const REFRESCO_MS = 5000;
const FUENTE = '"Figtree Variable", system-ui, sans-serif';

type Estado = { tipo: "carga" | "vivo" | "vacio" | "error"; texto: string };
const CARGANDO: Estado = { tipo: "carga", texto: "Cargando velas…" };

export default function Grafico() {
  const contenedor = useRef<HTMLElement>(null);
  const grafico = useRef<IChartApi>(null);
  const serie = useRef<ISeriesApi<"Candlestick">>(null);
  const [opciones, setOpciones] = useState<Opciones>();
  const [seleccion, setSeleccion] = useState<Seleccion>();
  const [estado, setEstado] = useState<Estado>(CARGANDO);
  const [hayVelas, setHayVelas] = useState(false);
  const [operacion, setOperacion] = useState<Operacion>();
  const [preguntando, setPreguntando] = useState(false); // El diálogo de quitar está abierto.
  const [quitada, setQuitada] = useState<Operacion>(); // Lo que aún se puede recuperar.
  const [retirada, setRetirada] = useState(false); // Se acaba de quitar: el foco va a «Colocar».
  const [confirmar, setConfirmar] = useGuardado("zentora-confirmar", true, siNo);
  const [pestana, setPestana] = useGuardado<Pestana>("zentora-pestana", "ficha", (p) =>
    ["ficha", "chat", "ajustes"].includes(p as string),
  );
  const [modelo, setModelo] = useState(AUTOMATICO);
  const [arrastre, setArrastre] = useState<Arrastre>();
  const [moviendo, setMoviendo] = useState(false); // Al arrastrar el gráfico, los controles se apartan.
  const lineas = useRef<ReturnType<typeof crearLineas>>(null);
  const mercado = opciones?.mercados.find((m) => m.nombre === seleccion?.mercado);
  const decimales = useRef(2); // Para las líneas, que se crean una sola vez.
  const amplia = useAmplia();
  const conectado = useConectado();
  const ficha = useFicha(seleccion?.mercado ?? "", operacion);

  useEffect(() => {
    const api = createChart(contenedor.current!, {
      autoSize: true,
      layout: { background: { color: color("fondo-grafico") }, textColor: color("suave"), fontSize: 12 },
      grid: { vertLines: { visible: false }, horzLines: { color: color("rejilla") } },
      rightPriceScale: { borderVisible: false },
      timeScale: { timeVisible: true, secondsVisible: false, borderVisible: false, rightOffset: 14 }, // Sitio para «Entrada» y «Objetivo» sin tapar la última vela.
      localization: { locale: "es-ES" },
    });
    grafico.current = api;
    // Alcistas huecas y bajistas rellenas: se distinguen sin el color.
    serie.current = api.addSeries(CandlestickSeries, {
      upColor: color("fondo-grafico"),
      borderUpColor: color("sube"),
      wickUpColor: color("sube"),
      downColor: color("baja"),
      borderDownColor: color("baja"),
      wickDownColor: color("baja"),
      priceLineColor: color("suave"),
    });
    lineas.current = crearLineas(
      api,
      serie.current,
      contenedor.current!,
      (campo, precio) => setOperacion((antes) => antes && { ...antes, [campo]: precio.toFixed(decimales.current) }),
      setArrastre,
    );
    // El lienzo no se repinta solo cuando llega la tipografía.
    document.fonts.load(`12px ${FUENTE}`).then(() => grafico.current?.applyOptions({ layout: { fontFamily: FUENTE } }));
    return () => {
      lineas.current?.quitar();
      lineas.current = null;
      serie.current = null;
      grafico.current = null;
      api.remove();
    };
  }, []);

  const analisis = useAnalisis(seleccion, serie); // Después del efecto que crea la serie.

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
        setEstado({ tipo: "error", texto: `${(error as Error).message} Reintentando…` });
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
    setHayVelas(false);
    setEstado(CARGANDO);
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
        } else if (velas.length > 0) {
          serie.current.setData(velas);
          cargada = true;
          setHayVelas(true);
        }
        const hora = new Date().toLocaleTimeString("es", { timeZone: "UTC", hour: "2-digit", minute: "2-digit" });
        setEstado(
          cargada
            ? { tipo: "vivo", texto: `En vivo · ${hora} UTC` }
            : { tipo: "vacio", texto: "No hay velas de este mercado en esta temporalidad. Prueba con otra." },
        );
      } catch (error) {
        if (control.signal.aborted) return;
        setEstado({ tipo: "error", texto: `${(error as Error).message} Reintentando…` });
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
    grafico.current?.applyOptions({ localization: { priceFormatter: (p: number) => cifra(p, mercado.decimales) } });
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
  useEffect(() => {
    setOperacion(undefined);
    setQuitada(undefined);
    setRetirada(false);
    setPreguntando(false);
  }, [seleccion?.mercado]);

  // Sin confirmación, lo quitado se puede recuperar unos segundos.
  function quitar(preguntar: boolean) {
    if (preguntar) return setPreguntando(true);
    setQuitada(operacion);
    setRetirada(true);
    setOperacion(undefined);
  }

  // Punto de partida: compra al último precio, con el stop a dos velas típicas y el objetivo al doble.
  function colocar() {
    const velas = ((serie.current?.data() ?? []) as Vela[]).slice(-50);
    const ultima = velas.at(-1);
    if (!ultima || !mercado) return;
    const rangos = velas.map((v) => v.high - v.low).sort((a, b) => a - b);
    const distancia = 2 * rangos[Math.floor(rangos.length / 2)];
    const precio = (valor: number) => valor.toFixed(mercado.decimales);
    setQuitada(undefined);
    setRetirada(false);
    setOperacion({
      entrada: precio(ultima.close),
      stop: precio(ultima.close - distancia),
      objetivo: precio(ultima.close + 2 * distancia),
      lote: String(mercado.lote_minimo),
      saldo: "",
      riesgo: "",
    });
  }

  function mover() {
    const fin = () => {
      setMoviendo(false);
      removeEventListener("pointermove", seguir);
      removeEventListener("pointerup", fin);
      removeEventListener("pointercancel", fin);
    };
    const seguir = () => setMoviendo(true);
    addEventListener("pointermove", seguir, { once: true });
    addEventListener("pointerup", fin);
    addEventListener("pointercancel", fin);
  }

  const elegir = (clave: keyof Seleccion) => (valor: string) =>
    setSeleccion((antes) => antes && { ...antes, [clave]: valor });
  const comoOpciones = (valores: string[] = []) => valores.map((valor) => ({ valor, texto: valor }));
  const aviso = !conectado
    ? { icono: <WifiOff size={16} aria-hidden />, texto: "Sin conexión. Se muestran los últimos datos recibidos." }
    : estado.tipo === "error" && hayVelas
      ? { icono: <CircleAlert size={16} aria-hidden />, texto: estado.texto }
      : undefined;

  return (
    <I18nProvider locale="es-ES">
      <div className="pantalla" data-moviendo={moviendo || undefined}>
        <header className="barra">
          <h1>Zentora</h1>
          <Selector
            etiqueta="Mercado"
            valor={seleccion?.mercado}
            opciones={comoOpciones(opciones?.mercados.map((m) => m.nombre))}
            alElegir={elegir("mercado")}
          />
          {amplia ? (
            <ToggleButtonGroup
              className="segmentos"
              aria-label="Temporalidad"
              selectionMode="single"
              disallowEmptySelection
              selectedKeys={seleccion ? [seleccion.temporalidad] : []}
              onSelectionChange={(claves) => elegir("temporalidad")(String([...claves][0]))}
            >
              {opciones?.temporalidades.map((t) => (
                <ToggleButton key={t} id={t}>
                  {t}
                </ToggleButton>
              ))}
            </ToggleButtonGroup>
          ) : (
            <Selector
              etiqueta="Temporalidad"
              valor={seleccion?.temporalidad}
              opciones={comoOpciones(opciones?.temporalidades)}
              alElegir={elegir("temporalidad")}
            />
          )}
          <span className="hueco" />
          <p className="vivo" data-tipo={estado.tipo}>
            {estado.tipo === "vivo" ? estado.texto : ""}
          </p>
          <BotonCapas {...analisis} />
        </header>

        <div className="lienzo">
          <p className="tendencia">
            <span>{analisis.tendencia}</span>
            <span className="suave">Describe lo ocurrido, no predice.</span>
          </p>
          <div className="grafico">
            <main ref={contenedor} aria-label="Gráfico de velas. Horas en UTC." onPointerDown={mover} />
            <Barridas
              grafico={grafico}
              serie={serie}
              barridas={analisis.barridas}
              decimales={mercado?.decimales ?? 2}
            />
            {aviso && (
              <p className="aviso" role="alert">
                {aviso.icono}
                {aviso.texto}
              </p>
            )}
            {!hayVelas && conectado && (
              <div className="estado" role="status">
                {estado.tipo === "carga" ? (
                  <LoaderCircle className="girando" size={24} aria-hidden />
                ) : (
                  <CircleAlert size={24} aria-hidden />
                )}
                <p>{estado.texto}</p>
              </div>
            )}
          </div>
          <p className="pie">Horas en UTC. Nexa no predice entradas. Zentora no opera.</p>
        </div>

        <Panel
          pestana={pestana}
          alElegir={setPestana}
          resumen={
            !operacion ? (
              <Button className="control principal colocar" onPress={colocar} isDisabled={!hayVelas}>
                Colocar operación
              </Button>
            ) : ficha.ficha ? (
              <div className="par">
                <Pierdes ficha={ficha.ficha} />
                <Ganas ficha={ficha.ficha} />
              </div>
            ) : (
              <p className="suave">{ficha.error || "Calculando el riesgo…"}</p>
            )
          }
          paneles={{
            ficha: (
              <FichaRiesgo
                operacion={operacion}
                estado={ficha}
                decimales={mercado?.decimales ?? 2}
                alCambiar={setOperacion}
                alColocar={colocar}
                alQuitar={() => quitar(confirmar)}
                recienQuitada={retirada}
              />
            ),
            chat: <Chat seleccion={seleccion} operacion={operacion} modelo={modelo} serie={serie} />,
            ajustes: (
              <Ajustes
                modelos={opciones?.modelos_chat ?? []}
                modelo={modelo}
                confirmar={confirmar}
                alConfirmar={setConfirmar}
                alElegir={(nuevo) => {
                  setModelo(nuevo);
                  localStorage.setItem("zentora-modelo", nuevo);
                }}
              />
            ),
          }}
        />

        {preguntando && operacion && seleccion && mercado && (
          <ConfirmarQuitar
            descripcion={describirOperacion(operacion, seleccion.mercado, mercado.decimales)}
            alCancelar={() => setPreguntando(false)}
            alQuitar={(noPreguntar) => {
              setPreguntando(false);
              if (noPreguntar) setConfirmar(false);
              setOperacion(undefined);
              setRetirada(true);
              setQuitada(noPreguntar ? operacion : undefined);
            }}
          />
        )}
        <div className="region-quitada" role="status">
          {quitada && !operacion && (
            <Quitada
              alDeshacer={() => {
                setOperacion(quitada);
                setQuitada(undefined);
              }}
              alCaducar={() => setQuitada(undefined)}
            />
          )}
        </div>

        {arrastre && (
          <div
            className="lectura"
            data-bajo={arrastre.y < 120 || undefined}
            data-dedo={arrastre.dedo || undefined}
            style={{ left: Math.min(innerWidth - 110, Math.max(110, arrastre.x)), top: arrastre.y }}
          >
            {!ficha.ficha ? (
              <p className="suave">{ficha.error || "Calculando…"}</p>
            ) : (
              <>
                {arrastre.campo !== "objetivo" && <Pierdes ficha={ficha.ficha} />}
                {arrastre.campo !== "stop" && <Ganas ficha={ficha.ficha} />}
              </>
            )}
          </div>
        )}
      </div>
    </I18nProvider>
  );
}

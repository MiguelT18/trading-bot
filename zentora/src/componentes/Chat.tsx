"use client";

// El chat con Nexa: la conversación arriba (tus mensajes a la derecha, los suyos a la izquierda) y el campo abajo.
import {
  ChartCandlestick,
  ChevronLeft,
  ChevronRight,
  CircleAlert,
  Mic,
  RotateCcw,
  SendHorizontal,
  Square,
  CopyPlus,
  Eraser,
  History,
  Plus,
  X,
  Undo2,
  WifiOff,
} from "lucide-react";
import { useEffect, useRef, useState, type KeyboardEvent, type RefObject } from "react";
import { Button } from "react-aria-components";

import type { Capa } from "@/capa/grafico";
import AccionesMensaje from "@/componentes/AccionesMensaje";
import "@/componentes/chat.css";
import Historial from "@/componentes/Historial";
import { useCuenta } from "@/componentes/Acceso";
import BotonIcono from "@/componentes/BotonIcono";
import { useDictado } from "@/componentes/dictado";
import Planes from "@/componentes/Planes";
import { riesgoGuardado } from "@/componentes/AjusteRiesgo";
import { type Operacion, type PasoChat, type RespuestaChat, type Seleccion } from "@/lib/api";
import {
  armarPeticion,
  AVISO_PRIVACIDAD,
  copiables,
  dibujosHasta,
  limpiarRespuesta,
  partirPrecios,
  sinCopiar,
  PREGUNTA_MAXIMA,
  temporalidadDe,
  textoDeNexa,
  unirDictado,
  type Mensaje,
} from "@/lib/chat";
import { claveCharla, guardarCharla, leerCharla } from "@/lib/conversaciones";
import { SESION_TERMINADA } from "@/lib/cuenta";
import { useConectado } from "@/lib/disposicion";
import { cambiarHistorial, citaDe, cuandoMensaje, nuevaConversacion, type Conversacion } from "@/lib/historial";
import { limpiarPlanes, type Plan } from "@/lib/planes";
import { sugerencias } from "@/lib/sugerencias";
import { abrir, esDeshacer, recorrer, RECORRIDO, type Accion } from "@/lib/pasos";
import { TRAZOS_MAXIMOS, type Punto, type TipoTrazo, type Trazo } from "@/lib/trazos";

const ESPERA_SIN_CUPO_MS = 60_000; // El cupo por minuto vuelve pronto: pasado esto se deja probar otra vez.
// Sin cupo o con los proveedores caídos no hay nada que hacer salvo esperar.
const soloEsperar = (fallo: Fallo) => fallo.codigo === "cupo" || fallo.codigo === "caidos";
const AVISAR_DESDE = PREGUNTA_MAXIMA - 100; // El contador solo aparece cuando empieza a importar.

type Turno = { temporalidad: string; pregunta: string; pasos: PasoChat[]; proveedor: string; modelo: string; deReserva: boolean; enCache: boolean; sinFormato: boolean; sinGuardar: boolean; planes: Plan[]; id?: string; cita?: string; reaccionPregunta?: string; reaccionRespuesta?: string; preguntado?: string; contestado?: string };

type Charla = { conversacion?: string; turnos: Turno[]; recorrido: typeof RECORRIDO; elegido?: number; texto: string };

class Fallo extends Error {
  constructor(
    mensaje: string,
    readonly codigo?: string,
  ) {
    super(mensaje);
  }
}

// Una respuesta puede tardar: Nexa espera hasta un minuto al modelo.
async function preguntarANexa(cuerpo: unknown, signal: AbortSignal): Promise<RespuestaChat & { sinGuardar: boolean; id?: string }> {
  let respuesta: Response;
  try {
    respuesta = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(cuerpo),
      signal,
      cache: "no-store",
    });
  } catch (error) {
    if (signal.aborted) throw error;
    throw new Fallo("Nexa no responde.");
  }
  const datos = await respuesta.json().catch(() => null);
  if (!respuesta.ok) {
    if (datos?.codigo === "sesion") dispatchEvent(new Event(SESION_TERMINADA));
    throw new Fallo(datos?.error ?? "Nexa no responde.", datos?.codigo);
  }
  const limpia = limpiarRespuesta(datos);
  if (!limpia) throw new Fallo("Nexa devolvió una respuesta que no se puede mostrar.");
  const id = typeof datos?.id === "string" ? datos.id : undefined;
  return { ...limpia, planes: limpiarPlanes(datos?.planes), sinGuardar: datos?.guardado === false, id };
}

// Reaccionar crea otro objeto para el mismo turno: se compara por su hora, o por el historial.
const mismoTurno = (a: Turno, b: Turno) => a === b || (a.preguntado === b.preguntado && a.id === b.id);

export default function Chat({
  seleccion,
  operacion,
  modelo,
  capa,
  trazosPropios,
  alCopiar,
  alPonerPlan,
  alCambiarMercado,
  temporalidades,
  alCambiarTemporalidad,
  alLimpiar,
  alRestaurar,
  decimales,
}: {
  seleccion: Seleccion | undefined;
  operacion: Operacion | undefined;
  modelo: string;
  capa: RefObject<Capa | null>;
  trazosPropios: readonly Trazo[];
  alCopiar: (nuevos: { tipo: TipoTrazo; puntos: Punto[] }[]) => void;
  alPonerPlan: (plan: Plan) => void;
  alCambiarMercado: (mercado: string) => void; // Al abrir una conversación de otro mercado.
  temporalidades: readonly string[];
  alCambiarTemporalidad: (temporalidad: string) => void; // La del paso que se enseña.
  alLimpiar: () => void; // Quita los dibujos del trader en este mercado.
  alRestaurar: () => void;
  decimales: number;
}) {
  const [turnos, setTurnos] = useState<Turno[]>([]);
  const [conversacion_id, setConversacionId] = useState<string>();
  const [verHistorial, setVerHistorial] = useState(false);
  const [cita, setCita] = useState(""); // El mensaje al que se va a responder.
  const [editando, setEditando] = useState<Turno>(); // La pregunta que se sustituirá al enviar.
  const [aviso, setAviso] = useState(""); // Un cambio del historial que no se pudo guardar.
  const [sinCupo, setSinCupo] = useState(false); // Mientras dura no se puede enviar. Vale para todos los mercados.
  useEffect(() => {
    if (!sinCupo) return;
    const espera = setTimeout(() => setSinCupo(false), ESPERA_SIN_CUPO_MS);
    return () => clearTimeout(espera);
  }, [sinCupo]);
  const [recorrido, setRecorrido] = useState(RECORRIDO); // Por dónde va la respuesta que se está viendo.
  const [elegido, setElegido] = useState<number>(); // Una respuesta anterior que se repasa; sin ella, la última.
  const [limpiado, setLimpiado] = useState<{ suyos: boolean; nexa: boolean }>(); // Lo último que quitó «Limpiar».
  const [texto, setTexto] = useState("");
  const [pendiente, setPendiente] = useState(""); // La pregunta enviada que aún no tiene respuesta.
  const [error, setError] = useState<Fallo>();
  const [porAvisar, setPorAvisar] = useState(false); // Antes del primer dictado se dice a dónde va el audio.
  const control = useRef<AbortController>(null);
  const conversacion = useRef<HTMLDivElement>(null);
  const redactar = useRef<HTMLDivElement>(null);
  const antesDeDictar = useRef("");
  const alPaso = useRef(false); // Al abrir una respuesta anterior, el foco va a su paso.
  const conectado = useConectado();
  const cuenta = useCuenta();
  const dictado = useDictado((oido) => setTexto(unirDictado(antesDeDictar.current, oido)));

  const activo = elegido ?? turnos.length - 1;
  const visto = turnos[activo];
  const trazos = visto && recorrido.dibujos === "puestos" ? dibujosHasta(visto.pasos, recorrido.paso) : [];
  const clave = JSON.stringify([recorrido.vuelta, trazos]); // Se repinta solo si cambian los dibujos, no con cada letra.
  const delPaso = visto?.pasos[recorrido.paso - 1]?.dibujos ?? [];
  const suyos = copiables(delPaso);
  const porCopiar = sinCopiar(suyos, trazosPropios);
  const sinSitio = porCopiar.length > TRAZOS_MAXIMOS - trazosPropios.length;
  const precios = trazos.flatMap((d) => [d.precio, d.precio2, d.precio3].filter((p) => p !== undefined));
  // Solo al llegar una respuesta o al moverse por ella: si el trader cambia después a mano, se respeta.
  function ensenar(pasos: PasoChat[], paso: number) {
    const temporalidad = temporalidadDe(pasos[paso - 1]?.texto ?? "", temporalidades);
    if (temporalidad) alCambiarTemporalidad(temporalidad);
  }

  function mandar(accion: Accion) {
    const total = visto?.pasos.length ?? 0;
    const despues = recorrer(recorrido, accion, total);
    if (visto && despues.vuelta !== recorrido.vuelta) ensenar(visto.pasos, despues.paso);
    setRecorrido((antes) => recorrer(antes, accion, total));
  }

  function repasar(turno: number, paso: number) {
    alPaso.current = true;
    ensenar(turnos[turno].pasos, paso);
    setElegido(turno);
    setRecorrido((antes) => abrir(antes, paso));
    setLimpiado(undefined);
  }

  const hayDibujos = trazos.length > 0 || trazosPropios.length > 0;
  function limpiar() {
    setLimpiado({ suyos: trazosPropios.length > 0, nexa: trazos.length > 0 });
    if (trazosPropios.length > 0) alLimpiar();
    if (trazos.length > 0) mandar("borrar");
  }
  function restaurar() {
    if (limpiado?.suyos) alRestaurar();
    if (limpiado?.nexa) mandar("deshacer");
    setLimpiado(undefined);
  }
  // Con algo nuevo en el gráfico, deshacer la limpieza ya no tiene sentido.
  useEffect(() => {
    if (hayDibujos) setLimpiado(undefined);
  }, [hayDibujos]);

  // Los precios y las zonas de un mercado no sirven en otro: cada uno tiene su conversación, que sigue al volver.
  const charla = claveCharla(cuenta?.usuario.usuario, seleccion?.mercado);
  const [dueno, setDueno] = useState(""); // De quién es lo que hay en pantalla.
  useEffect(() => {
    control.current?.abort();
    const antes = leerCharla<Charla>(charla);
    setDueno(charla);
    setConversacionId(antes?.conversacion ?? nuevaConversacion());
    setCita("");
    setEditando(undefined);
    setAviso("");
    setTurnos(antes?.turnos ?? []);
    setElegido(antes?.elegido);
    setRecorrido(antes?.recorrido ?? RECORRIDO);
    setTexto(antes?.texto ?? "");
    setLimpiado(undefined);
    setError(undefined);
    setPendiente("");
  }, [charla]);

  // Una pregunta sin respuesta vuelve al campo: si se sale a mitad, se puede reenviar.
  useEffect(() => {
    guardarCharla(dueno, { conversacion: conversacion_id, turnos, recorrido, elegido, texto: texto || pendiente } satisfies Charla);
  }, [dueno, conversacion_id, turnos, recorrido, elegido, texto, pendiente]);

  useEffect(() => {
    if (recorrido.dibujos !== "borrados") return;
    const alTeclear = (e: globalThis.KeyboardEvent) => {
      if (!esDeshacer(e) || e.defaultPrevented) return;
      e.preventDefault();
      if (limpiado) restaurar();
      else mandar("deshacer");
    };
    addEventListener("keydown", alTeclear, true); // Antes que los dibujos del trader.
    return () => removeEventListener("keydown", alTeclear, true);
  }, [recorrido.dibujos, limpiado]);

  useEffect(
    () => () => {
      control.current?.abort();
    },
    [],
  );

  useEffect(() => {
    capa.current?.nexa.pintar(trazos, recorrido.vuelta, delPaso.length);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- `clave` ya representa a `trazos`.
  }, [clave, capa]);

  useEffect(() => {
    const lista = conversacion.current;
    // Sin mensajes se queda arriba: la bienvenida se lee desde el principio.
    if (lista) lista.scrollTop = turnos.length || pendiente || error ? lista.scrollHeight : 0;
  }, [turnos, pendiente, error]);

  // Al moverse por los pasos se ven el texto y sus mandos, sin saltar al final de la conversación.
  useEffect(() => {
    const lista = conversacion.current;
    const turno = lista?.querySelector("[data-activo]");
    const paso = turno?.querySelector<HTMLElement>(".paso");
    const mandos = turno?.querySelector(".mandos");
    if (!lista || !paso || !mandos) return;
    const marco = lista.getBoundingClientRect();
    const sobra = mandos.getBoundingClientRect().bottom - marco.bottom;
    const falta = marco.top - paso.getBoundingClientRect().top;
    if (falta > 0) lista.scrollTop -= falta;
    else if (sobra > 0) lista.scrollTop += sobra;
    if (alPaso.current) paso.focus({ preventScroll: true });
    alPaso.current = false;
  }, [activo, recorrido.paso, recorrido.vuelta]);

  // Si el chat deja de verse (otra pestaña o panel cerrado), el micrófono no se queda abierto.
  useEffect(() => {
    if (!dictado.escuchando) return;
    const vigia = new IntersectionObserver(([entrada]) => !entrada.isIntersecting && dictado.cortar());
    vigia.observe(redactar.current!);
    return () => vigia.disconnect();
  }, [dictado.escuchando]);

  function dictar() {
    antesDeDictar.current = texto;
    dictado.empezar();
  }

  function pulsarMicro() {
    if (dictado.escuchando) return dictado.parar();
    if (localStorage.getItem("zentora-dictado")) return dictar();
    setPorAvisar(true);
  }

  function empezarDeCero(nuevos: Turno[] = [], id = nuevaConversacion()) {
    control.current?.abort();
    setConversacionId(id);
    setTurnos(nuevos);
    setElegido(undefined);
    setRecorrido((antes) => ({ ...RECORRIDO, vuelta: antes.vuelta + 1 }));
    setCita("");
    setEditando(undefined);
    setTexto("");
    setPendiente("");
    setError(undefined);
    setAviso("");
    setLimpiado(undefined);
    setVerHistorial(false);
  }

  function abrirConversacion(guardada: Conversacion) {
    const nuevos = guardada.turnos.flatMap((t): Turno[] => {
      const limpia = limpiarRespuesta({ pasos: t.pasos });
      if (!limpia) return [];
      return [{
        temporalidad: t.temporalidad, pregunta: t.pregunta, pasos: limpia.pasos, proveedor: t.proveedor, modelo: t.modelo,
        deReserva: false, enCache: false, sinFormato: false, sinGuardar: false, planes: [], id: t.id, cita: t.cita, preguntado: t.momento, contestado: t.momento,
        reaccionPregunta: t.reaccion_pregunta, reaccionRespuesta: t.reaccion_respuesta,
      }];
    });
    const id = nuevaConversacion(guardada.id);
    if (guardada.mercado === seleccion?.mercado) return empezarDeCero(nuevos, id);
    // Cada mercado tiene su conversación en pantalla: se deja puesta en el suyo y se cambia de mercado.
    guardarCharla(claveCharla(cuenta?.usuario.usuario, guardada.mercado),
      { conversacion: id, turnos: nuevos, recorrido: RECORRIDO, texto: "" } satisfies Charla);
    setVerHistorial(false);
    alCambiarMercado(guardada.mercado);
  }

  // Borrar quita la pregunta con su respuesta; si no se pudo borrar en el historial, se queda.
  async function eliminar(turno: Turno) {
    setAviso("");
    try {
      if (turno.id) await cambiarHistorial("borrar", { ids: [turno.id] });
    } catch (fallo) {
      return setAviso(`No se pudo eliminar. ${(fallo as Error).message}`);
    }
    setTurnos((antes) => antes.filter((t) => t !== turno && !(turno.id && t.id === turno.id)));
    if (editando && mismoTurno(editando, turno)) {
      // Lo que se estaba editando ya no existe.
      setEditando(undefined);
      setCita("");
      setTexto("");
    }
    setElegido(undefined);
    setRecorrido((antes) => ({ ...RECORRIDO, vuelta: antes.vuelta + 1 }));
  }

  async function reaccionar(turno: Turno, de: "pregunta" | "respuesta", reaccion: string) {
    const campo = de === "pregunta" ? "reaccionPregunta" : "reaccionRespuesta";
    const poner = (valor: string) =>
      setTurnos((antes) => antes.map((t) => (t.id === turno.id ? { ...t, [campo]: valor } : t)));
    setAviso("");
    poner(reaccion);
    try {
      await cambiarHistorial("reaccion", { id: turno.id, de, reaccion });
    } catch (fallo) {
      poner(turno[campo] ?? "");
      setAviso(`No se pudo guardar la reacción. ${(fallo as Error).message}`);
    }
  }

  function escribirEnElCampo() {
    redactar.current?.querySelector("textarea")?.focus();
  }

  function responder(texto: string) {
    setEditando(undefined);
    setCita(citaDe(texto));
    escribirEnElCampo();
  }

  function editar(turno: Turno) {
    setCita(turno.cita ?? "");
    setEditando(turno);
    setTexto(turno.pregunta);
    escribirEnElCampo();
  }

  /** Sin argumento envía lo escrito; una sugerencia va directa y no toca lo que haya en el campo. */
  async function enviar(sugerida?: string) {
    const pregunta = (sugerida ?? texto).trim();
    if (!seleccion || pendiente || !pregunta || !conectado || sinCupo) return;
    dictado.cortar();
    const sustituido = sugerida ? undefined : editando;
    const citado = sugerida ? "" : cita;
    const desde = sustituido ? turnos.findIndex((t) => mismoTurno(t, sustituido)) : -1;
    const previos = desde < 0 ? turnos : turnos.slice(0, desde);
    const historial: Mensaje[] = previos.flatMap((t) => [
      { rol: "usuario" as const, texto: t.pregunta },
      { rol: "nexa" as const, texto: textoDeNexa(t.pasos) },
    ]);
    control.current?.abort();
    const actual = new AbortController();
    control.current = actual;
    setPendiente(pregunta);
    const preguntado = new Date().toISOString();
    if (!sugerida) setTexto("");
    setError(undefined);
    try {
      const respuesta = await preguntarANexa(armarPeticion(seleccion, pregunta, historial, operacion, modelo, trazosPropios, riesgoGuardado(), { conversacion: conversacion_id, cita: citado }), actual.signal);
      if (actual.signal.aborted) return;
      setTurnos((antes) => [
        ...antes.filter((t) => !sustituido || !mismoTurno(t, sustituido)),
        {
          temporalidad: seleccion.temporalidad,
          pregunta,
          pasos: respuesta.pasos,
          proveedor: respuesta.proveedor,
          modelo: respuesta.modelo,
          deReserva: respuesta.de_reserva,
          enCache: respuesta.en_cache === true,
          sinFormato: respuesta.formato === "texto",
          sinGuardar: respuesta.sinGuardar,
          planes: respuesta.planes,
          id: respuesta.id,
          cita: citado,
          preguntado,
          contestado: new Date().toISOString(),
        },
      ]);
      setElegido(undefined);
      setRecorrido((antes) => ({ ...RECORRIDO, vuelta: antes.vuelta + 1 }));
      ensenar(respuesta.pasos, 1);
      setLimpiado(undefined);
      if (!sugerida) {
        setCita("");
        setEditando(undefined);
      }
      // La versión anterior se quita del historial solo cuando la nueva ya está contestada.
      if (sustituido?.id && !respuesta.id) {
        setAviso("La respuesta nueva no se guardó: en el historial sigue la anterior.");
      } else if (sustituido?.id && sustituido.id !== respuesta.id) {
        void cambiarHistorial("borrar", { ids: [sustituido.id] }).catch(() =>
          setAviso("La versión anterior sigue en el historial: no se pudo eliminar."),
        );
      }
    } catch (fallo) {
      if (actual.signal.aborted) return;
      setError(fallo as Fallo);
      if (soloEsperar(fallo as Fallo)) setSinCupo(true);
      setTexto((escrito) => escrito || pregunta); // Para reintentar sin volver a escribirla.
    }
    setPendiente("");
  }

  function teclear(e: KeyboardEvent<HTMLTextAreaElement>) {
    // En pantallas táctiles Intro hace un salto de línea: se envía con el botón.
    if (e.key !== "Enter" || e.shiftKey || matchMedia("(pointer: coarse)").matches) return;
    e.preventDefault();
    if (e.nativeEvent.isComposing || e.keyCode === 229) return; // Teclados que componen caracteres.
    void enviar();
  }

  return (
    <div className="chat">
      <div className="barra-chat">
        <Button className="discreto" aria-pressed={verHistorial} onPress={() => setVerHistorial(!verHistorial)}>
          {verHistorial ? <ChevronLeft size={16} aria-hidden /> : <History size={16} aria-hidden />}
          {verHistorial ? "Volver al chat" : "Historial"}
        </Button>
        <span className="hueco" />
        {!verHistorial && (hayDibujos || limpiado) && (
          // Es el mismo botón: así el foco no se pierde al limpiar ni al deshacer.
          <Button className="discreto limpiar" onPress={limpiado && !hayDibujos ? restaurar : limpiar}>
            {limpiado && !hayDibujos ? <Undo2 size={16} aria-hidden /> : <Eraser size={16} aria-hidden />}
            {limpiado && !hayDibujos ? "Deshacer" : "Limpiar dibujos"}
          </Button>
        )}
        {!verHistorial && turnos.length > 0 && (
          <Button className="discreto nueva" onPress={() => empezarDeCero()}>
            <Plus size={16} aria-hidden /> Nueva
          </Button>
        )}
      </div>

      {verHistorial && (
        <Historial
          alAbrir={abrirConversacion}
          alBorrar={(borrada) => {
            if (turnos.some((t) => borrada.turnos.some((b) => b.id === t.id))) {
              empezarDeCero();
              setVerHistorial(true);
            }
          }}
        />
      )}
      <div ref={conversacion} className="conversacion" role="log" aria-label="Conversación con Nexa" hidden={verHistorial}>
        {turnos.length === 0 && !pendiente && (
          <div className="bienvenida">
            <p>Pregúntame por este gráfico. No predigo: decides tú.</p>
            <p className="suave">Veo tus precios y dibujos, nunca tu saldo.</p>
            <ul>
              {sugerencias(seleccion?.mercado).map((s) => (
                <li key={s}>
                  <Button className="sugerencia" isDisabled={!seleccion || !conectado || sinCupo} onPress={() => void enviar(s)}>
                    {s}
                  </Button>
                </li>
              ))}
            </ul>
          </div>
        )}
        {turnos.map((turno, n) => {
          const esActivo = n === activo;
          return (
            <div key={turno.preguntado ?? turno.id ?? n} className="turno" data-activo={esActivo || undefined}>
              <div className="mensaje del-trader">
                <p className="burbuja mia">
                  {turno.cita && <span className="cita">{turno.cita}</span>}
                  <span className="solo-lector">Tú: </span>
                  {turno.pregunta}
                </p>
                <div className="pie-mensaje">
                  <AccionesMensaje
                    texto={turno.pregunta}
                    reaccion={turno.reaccionPregunta ?? ""}
                    alResponder={() => responder(turno.pregunta)}
                    alReaccionar={turno.id ? (r) => void reaccionar(turno, "pregunta", r) : undefined}
                    alEditar={() => editar(turno)}
                    alBorrar={() => void eliminar(turno)}
                  />
                  <time dateTime={turno.preguntado}>{cuandoMensaje(turno.preguntado)}</time>
                </div>
              </div>

              <div className="mensaje de-nexa">
                {/* Una sola tarjeta: el texto y, dentro, lo que mueve el gráfico. */}
                <div className="tarjeta-nexa">
                  {!esActivo ? (
                    <>
                      {turno.pasos.map((paso, i) => (
                        <p key={i}>
                          <span className="solo-lector">Nexa: </span>
                          {paso.texto}
                        </p>
                      ))}
                      {turno.pasos.some((p) => p.dibujos.length > 0) && (
                        <Button className="discreto repasar" data-ver-grafico="" onPress={() => repasar(n, 1)}>
                          <ChartCandlestick size={14} aria-hidden /> Ver en el gráfico
                        </Button>
                      )}
                    </>
                  ) : (
                    <>
                  <p key={`${recorrido.vuelta}-${recorrido.paso}`} className="paso" tabIndex={-1}>
                    <span className="solo-lector">Nexa: </span>
                    {partirPrecios(turno.pasos[recorrido.paso - 1].texto, precios, decimales).map((trozo, i) =>
                      trozo.precio === undefined ? (
                        trozo.texto
                      ) : (
                        <Button
                          key={i}
                          className="cifra"
                          aria-label={`Señalar ${trozo.texto} en el gráfico`}
                          onPress={() => capa.current?.nexa.destacar(trozo.precio!)}
                        >
                          {trozo.texto}
                        </Button>
                      ),
                    )}
                  </p>
                  <div className="mandos" role="group" aria-label="Pasos de la explicación">
                    {turno.pasos.length > 1 && (
                      <>
                        <BotonIcono nombre={recorrido.paso === 1 ? "Es el primer paso" : "Paso anterior"} data-tope={recorrido.paso === 1 || undefined} onPress={() => mandar("anterior")}>
                          <ChevronLeft size={18} />
                        </BotonIcono>
                        <span className="progreso">
                          <span>
                            {recorrido.paso} de {turno.pasos.length}
                          </span>
                          <span className="tramos" aria-hidden>
                            {turno.pasos.map((_, i) => (
                              <i key={i} data-hecho={i < recorrido.paso || undefined} />
                            ))}
                          </span>
                        </span>
                        <BotonIcono
                          nombre={recorrido.paso === turno.pasos.length ? "Es el último paso" : "Paso siguiente"}
                          data-tope={recorrido.paso === turno.pasos.length || undefined}
                          onPress={() => mandar("siguiente")}
                        >
                          <ChevronRight size={18} />
                        </BotonIcono>
                        <BotonIcono nombre="Repetir la explicación" onPress={() => mandar("repetir")}>
                          <RotateCcw size={18} />
                        </BotonIcono>
                      </>
                    )}
                    {(trazos.length > 0 || recorrido.dibujos === "borrados") && (
                      // Es el mismo botón: así el foco no se pierde al borrar ni al deshacer.
                      <BotonIcono
                        nombre={recorrido.dibujos === "borrados" ? "Deshacer" : "Borrar dibujos"}
                        onPress={() => mandar(recorrido.dibujos === "borrados" ? "deshacer" : "borrar")}
                      >
                        {recorrido.dibujos === "borrados" ? (
                          <span className="deshacer">
                            <Undo2 size={18} /> Deshacer
                          </span>
                        ) : (
                          <Eraser size={18} />
                        )}
                      </BotonIcono>
                    )}
                    {suyos.length > 0 && recorrido.dibujos === "puestos" && (
                      <BotonIcono
                        nombre={porCopiar.length === 0 ? "Copiado a tus dibujos" : sinSitio ? "No caben más dibujos" : "Copiar a mis dibujos"}
                        data-tope={porCopiar.length === 0 || sinSitio || undefined}
                        onPress={() => !sinSitio && alCopiar(porCopiar)}
                      >
                        <CopyPlus size={18} />
                      </BotonIcono>
                    )}
                    {trazos.length > 0 && (
                      <BotonIcono nombre="Ver en el gráfico" className="icono ver-grafico" data-ver-grafico="" onPress={() => mandar("ver")}>
                        <ChartCandlestick size={18} />
                      </BotonIcono>
                    )}
                  </div>
                    </>
                  )}
                </div>
                <div className="pie-mensaje">
                  <span className="firma" title={[turno.modelo, turno.deReserva && "de reserva", turno.enCache && "respuesta guardada"].filter(Boolean).join(" · ")}>
                    Nexa · <time dateTime={turno.contestado}>{cuandoMensaje(turno.contestado)}</time>
                    {turno.proveedor && ` · ${turno.proveedor}`}
                  </span>
                  <AccionesMensaje
                    texto={textoDeNexa(turno.pasos)}
                    reaccion={turno.reaccionRespuesta ?? ""}
                    alResponder={() => responder(textoDeNexa(turno.pasos))}
                    alReaccionar={turno.id ? (r) => void reaccionar(turno, "respuesta", r) : undefined}
                    alBorrar={() => void eliminar(turno)}
                  />
                </div>
              </div>
              {/* Solo bajo la última respuesta: los precios de las anteriores ya quedaron atrás. */}
              {n === turnos.length - 1 && turno.planes.length > 0 && (
                <Planes
                  planes={turno.planes}
                  oculto={recorrido.paso < turno.pasos.length}
                  decimales={decimales}
                  alPoner={alPonerPlan}
                />
              )}
              {esActivo && trazos.length > 0 && turno.temporalidad !== seleccion?.temporalidad && (
                <small className="suave">Niveles calculados en {turno.temporalidad}.</small>
              )}
              {esActivo && sinSitio && suyos.length > 0 && (
                <small className="suave">Para copiarlos, borra algún dibujo tuyo: caben {TRAZOS_MAXIMOS}.</small>
              )}
              {esActivo && turno.sinFormato && <small className="suave">Nexa no pudo dibujar esta respuesta.</small>}
              {turno.sinGuardar && <small className="suave">No se pudo guardar en tu registro.</small>}
            </div>
          );
        })}
        {pendiente && (
          <div className="turno">
            <p className="burbuja mia">
              <span className="solo-lector">Tú: </span>
              {pendiente}
            </p>
            <p className="burbuja suya escribiendo">
              <span className="solo-lector">Nexa está pensando</span>
              <i aria-hidden />
              <i aria-hidden />
              <i aria-hidden />
            </p>
            <small className="suave">Puede tardar hasta un minuto.</small>
          </div>
        )}
        {error && (
          <div className="fallo" data-cupo={soloEsperar(error) || undefined}>
            <CircleAlert size={18} aria-hidden />
            <div>
              <strong>
                {error.codigo === "cupo" ? "Sin cupo gratuito" : error.codigo === "caidos" ? "Nexa no disponible" : "No ha llegado respuesta"}
              </strong>
              {!soloEsperar(error) && <p>{error.message}</p>}
              <p className="suave">
                {soloEsperar(error) ? (sinCupo ? "Espera un minuto." : "Ya puedes probar otra vez.") : "Tu pregunta sigue en el campo."}
              </p>
            </div>
          </div>
        )}
      </div>

      <div ref={redactar} className="redactar" hidden={verHistorial}>
        {aviso && (
          <p className="nota error" role="alert">
            {aviso}
          </p>
        )}
        {(editando || cita) && (
          <p className="sobre">
            <span>{editando ? "Editando: sustituirá a esa pregunta y su respuesta" : `Respondiendo a: ${cita}`}</span>
            <BotonIcono
              nombre={editando ? "Cancelar la edición" : "Quitar la cita"}
              onPress={() => {
                if (editando) setTexto("");
                setEditando(undefined);
                setCita("");
              }}
            >
              <X size={16} />
            </BotonIcono>
          </p>
        )}
        {!conectado && (
          <p className="nota" role="status">
            <WifiOff size={14} aria-hidden /> Sin conexión: podrás preguntar cuando vuelva.
          </p>
        )}
        {porAvisar && (
          <div className="nota permiso" role="alertdialog" aria-label="Antes de dictar">
            <p>
              El dictado lo hace tu navegador. En Chrome, el audio se envía a Google. Verás el texto antes de enviarlo.
            </p>
            <div className="acciones">
              <Button
                className="control principal"
                autoFocus
                onPress={() => {
                  localStorage.setItem("zentora-dictado", "1");
                  setPorAvisar(false);
                  dictar();
                }}
              >
                Dictar
              </Button>
              <Button className="discreto" onPress={() => setPorAvisar(false)}>
                Cancelar
              </Button>
            </div>
          </div>
        )}
        {dictado.escuchando && (
          <p className="nota escuchando" role="status">
            Escuchando… Pulsa el cuadrado para parar.
          </p>
        )}
        {dictado.fallo && (
          <p className="nota error" role="alert">
            {dictado.fallo}
          </p>
        )}
        <form
          onSubmit={(evento) => {
            evento.preventDefault();
            void enviar();
          }}
        >
          <div className="entrada">
            <textarea
              name="pregunta"
              aria-label="Tu pregunta"
              placeholder="Pregunta a Nexa"
              autoComplete="off"
              value={texto}
              maxLength={PREGUNTA_MAXIMA}
              rows={1}
              readOnly={dictado.escuchando}
              onChange={(e) => setTexto(e.target.value)}
              onKeyDown={teclear}
            />
            {dictado.disponible && (
              <Button
                className="micro"
                aria-label={dictado.escuchando ? "Parar el dictado" : "Dictar la pregunta"}
                data-escuchando={dictado.escuchando || undefined}
                onPress={pulsarMicro}
              >
                {dictado.escuchando ? <Square size={16} /> : <Mic size={18} />}
              </Button>
            )}
          </div>
          <Button
            type="submit"
            className="redondo enviar"
            data-oculto={!texto.trim() || undefined}
            aria-label={sinCupo ? "Enviar (sin cupo por ahora)" : "Enviar"}
            isDisabled={!texto.trim() || !seleccion || Boolean(pendiente) || !conectado || sinCupo}
          >
            <SendHorizontal size={20} aria-hidden />
          </Button>
        </form>
        <p className="suave aviso-chat">
          {texto.length >= AVISAR_DESDE && `${texto.length} de ${PREGUNTA_MAXIMA}. `}
          {AVISO_PRIVACIDAD}
          {cuenta && " El chat se guarda."}
        </p>
      </div>
    </div>
  );
}

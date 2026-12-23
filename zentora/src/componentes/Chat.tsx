"use client";

// El chat con Nexa: la conversación arriba (tus mensajes a la derecha, los suyos a la izquierda) y el campo abajo.
import type { ISeriesApi } from "lightweight-charts";
import { ChartCandlestick, ChevronRight, CircleAlert, Mic, SendHorizontal, Square, Trash2, WifiOff } from "lucide-react";
import { useEffect, useRef, useState, type KeyboardEvent, type RefObject } from "react";
import { Button } from "react-aria-components";

import { crearDibujosChat } from "@/componentes/dibujosChat";
import { useDictado } from "@/componentes/dictado";
import { type Operacion, type PasoChat, type RespuestaChat, type Seleccion } from "@/lib/api";
import {
  armarPeticion,
  AVISO_PRIVACIDAD,
  dibujosHasta,
  limpiarRespuesta,
  PREGUNTA_MAXIMA,
  textoDeNexa,
  unirDictado,
  type Mensaje,
} from "@/lib/chat";
import { useConectado } from "@/lib/disposicion";

const SUGERENCIAS = ["¿Qué ves en el gráfico?", "Explícame las zonas de liquidez", "¿Cómo está la tendencia?"];
const AVISAR_DESDE = PREGUNTA_MAXIMA - 100; // El contador solo aparece cuando empieza a importar.

type Turno = { pregunta: string; pasos: PasoChat[]; proveedor: string; modelo: string; deReserva: boolean; sinFormato: boolean };

class Fallo extends Error {
  constructor(
    mensaje: string,
    readonly codigo?: string,
  ) {
    super(mensaje);
  }
}

// Una respuesta puede tardar: Nexa espera hasta un minuto al modelo.
async function preguntarANexa(cuerpo: unknown, signal: AbortSignal): Promise<RespuestaChat> {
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
  if (!respuesta.ok) throw new Fallo(datos?.error ?? "Nexa no responde.", datos?.codigo);
  const limpia = limpiarRespuesta(datos);
  if (!limpia) throw new Fallo("Nexa devolvió una respuesta que no se puede mostrar.");
  return limpia;
}

export default function Chat({
  seleccion,
  operacion,
  modelo,
  serie,
}: {
  seleccion: Seleccion | undefined;
  operacion: Operacion | undefined;
  modelo: string;
  serie: RefObject<ISeriesApi<"Candlestick"> | null>;
}) {
  const [turnos, setTurnos] = useState<Turno[]>([]);
  const [visibles, setVisibles] = useState(0); // Pasos mostrados de la última respuesta.
  const [texto, setTexto] = useState("");
  const [pendiente, setPendiente] = useState(""); // La pregunta enviada que aún no tiene respuesta.
  const [error, setError] = useState<Fallo>();
  const [borrados, setBorrados] = useState(false);
  const [porAvisar, setPorAvisar] = useState(false); // Antes del primer dictado se dice a dónde va el audio.
  const dibujos = useRef<{ serie: ISeriesApi<"Candlestick">; capa: ReturnType<typeof crearDibujosChat> }>(null);
  const control = useRef<AbortController>(null);
  const conversacion = useRef<HTMLDivElement>(null);
  const redactar = useRef<HTMLDivElement>(null);
  const antesDeDictar = useRef("");
  const conectado = useConectado();
  const dictado = useDictado((oido) => setTexto(unirDictado(antesDeDictar.current, oido)));

  const ultimo = turnos.at(-1);
  const trazos = ultimo && !borrados ? dibujosHasta(ultimo.pasos, visibles) : [];
  const clave = JSON.stringify(trazos); // Se repinta solo si cambian los dibujos, no con cada letra escrita.

  // Los precios y las zonas de un mercado no sirven en otro: se empieza de cero.
  useEffect(() => {
    control.current?.abort();
    setTurnos([]);
    setVisibles(0);
    setError(undefined);
    setPendiente("");
    setBorrados(false);
  }, [seleccion?.mercado]);

  // Los niveles de otra temporalidad ya no son los de la respuesta: se quitan los dibujos, no la conversación.
  useEffect(() => {
    setBorrados(true);
  }, [seleccion?.temporalidad]);

  useEffect(
    () => () => {
      control.current?.abort();
    },
    [],
  );

  // La serie la crea el efecto del gráfico (en el padre), después de montar este componente.
  useEffect(() => {
    if (!serie.current) return;
    if (dibujos.current?.serie !== serie.current) dibujos.current = { serie: serie.current, capa: crearDibujosChat(serie.current) };
    dibujos.current.capa.pintar(trazos);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- `clave` ya representa a `trazos`.
  }, [clave, serie]);

  useEffect(() => {
    const lista = conversacion.current;
    if (lista) lista.scrollTop = lista.scrollHeight;
  }, [turnos, visibles, pendiente, error]);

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

  /** Sin argumento envía lo escrito; una sugerencia va directa y no toca lo que haya en el campo. */
  async function enviar(sugerida?: string) {
    const pregunta = (sugerida ?? texto).trim();
    if (!seleccion || pendiente || !pregunta || !conectado) return;
    dictado.cortar();
    const historial: Mensaje[] = turnos.flatMap((t) => [
      { rol: "usuario" as const, texto: t.pregunta },
      { rol: "nexa" as const, texto: textoDeNexa(t.pasos) },
    ]);
    control.current?.abort();
    const actual = new AbortController();
    control.current = actual;
    setPendiente(pregunta);
    if (!sugerida) setTexto("");
    setError(undefined);
    try {
      const respuesta = await preguntarANexa(armarPeticion(seleccion, pregunta, historial, operacion, modelo), actual.signal);
      if (actual.signal.aborted) return;
      setTurnos((antes) => [
        ...antes,
        {
          pregunta,
          pasos: respuesta.pasos,
          proveedor: respuesta.proveedor,
          modelo: respuesta.modelo,
          deReserva: respuesta.de_reserva,
          sinFormato: respuesta.formato === "texto",
        },
      ]);
      setVisibles(1);
      setBorrados(false);
    } catch (fallo) {
      if (actual.signal.aborted) return;
      setError(fallo as Fallo);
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
      <div className="titulo">
        <h2>Nexa</h2>
        {trazos.length > 0 && (
          <Button className="discreto" onPress={() => setBorrados(true)}>
            <Trash2 size={16} aria-hidden /> Borrar dibujos
          </Button>
        )}
      </div>

      <div ref={conversacion} className="conversacion" role="log" aria-label="Conversación con Nexa">
        {turnos.length === 0 && !pendiente && (
          <div className="bienvenida">
            <p>Explico lo que se ve en el gráfico. No predigo ni recomiendo comprar o vender: decides tú.</p>
            <p className="suave">Si hay una operación colocada, veo sus precios (nunca tu saldo).</p>
            <ul>
              {SUGERENCIAS.map((s) => (
                <li key={s}>
                  <Button className="sugerencia" isDisabled={!seleccion || !conectado} onPress={() => void enviar(s)}>
                    {s}
                  </Button>
                </li>
              ))}
            </ul>
          </div>
        )}
        {turnos.map((turno, n) => {
          const esUltimo = n === turnos.length - 1;
          const pasos = esUltimo ? turno.pasos.slice(0, visibles) : turno.pasos;
          return (
            <div key={n} className="turno">
              <p className="burbuja mia">
                <span className="solo-lector">Tú: </span>
                {turno.pregunta}
              </p>
              {pasos.map((paso, i) => (
                <p key={i} className="burbuja suya">
                  <span className="solo-lector">Nexa: </span>
                  {turno.pasos.length > 1 && <small>Paso {i + 1}. </small>}
                  {paso.texto}
                </p>
              ))}
              {esUltimo && (
                <div className="acciones">
                  {visibles < turno.pasos.length && (
                    <Button className="control" onPress={() => setVisibles(visibles + 1)}>
                      Siguiente paso ({visibles} de {turno.pasos.length})
                      <ChevronRight size={16} aria-hidden />
                    </Button>
                  )}
                  {trazos.length > 0 && (
                    <Button className="control ver-grafico" data-ver-grafico="">
                      <ChartCandlestick size={16} aria-hidden />
                      Ver en el gráfico
                    </Button>
                  )}
                </div>
              )}
              {esUltimo && turno.sinFormato && <small className="suave">Nexa no pudo dibujar esta respuesta.</small>}
              {turno.modelo && (
                <small className="suave">
                  Contestó {turno.proveedor ? `${turno.proveedor} · ` : ""}
                  {turno.modelo}
                  {turno.deReserva ? " (de reserva)" : ""}
                </small>
              )}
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
          <div className="fallo" data-cupo={error.codigo === "cupo" || undefined}>
            <CircleAlert size={18} aria-hidden />
            <div>
              <strong>{error.codigo === "cupo" ? "Sin cupo gratuito por ahora" : "No ha llegado respuesta"}</strong>
              <p>{error.message}</p>
              <p className="suave">
                {error.codigo === "cupo"
                  ? "El gráfico y la ficha siguen funcionando. Tu pregunta está en el campo para enviarla más tarde."
                  : "Tu pregunta sigue en el campo para volver a enviarla."}
              </p>
            </div>
          </div>
        )}
      </div>

      <div ref={redactar} className="redactar">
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
            aria-label="Enviar"
            isDisabled={!texto.trim() || !seleccion || Boolean(pendiente) || !conectado}
          >
            <SendHorizontal size={20} aria-hidden />
          </Button>
        </form>
        <p className="suave">
          {texto.length >= AVISAR_DESDE && `${texto.length} de ${PREGUNTA_MAXIMA}. `}
          {AVISO_PRIVACIDAD}
          {!dictado.disponible && " Este navegador no permite dictar."}
        </p>
      </div>
    </div>
  );
}

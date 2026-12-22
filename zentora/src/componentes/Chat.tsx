"use client";

import type { ISeriesApi } from "lightweight-charts";
import { useEffect, useRef, useState, type RefObject } from "react";

import { crearDibujosChat } from "@/componentes/dibujosChat";
import { type Operacion, type PasoChat, type RespuestaChat, type Seleccion } from "@/lib/api";
import {
  armarPeticion,
  AVISO_PRIVACIDAD,
  dibujosHasta,
  limpiarRespuesta,
  PREGUNTA_MAXIMA,
  textoDeNexa,
  type Mensaje,
} from "@/lib/chat";

// Una respuesta puede tardar: Nexa espera hasta un minuto al modelo.
const SUGERENCIAS = ["¿Qué ves en el gráfico?", "Explícame las zonas de liquidez", "¿Cómo está la tendencia?"];

type Turno = { pregunta: string; pasos: PasoChat[]; proveedor: string; modelo: string; deReserva: boolean; sinFormato: boolean };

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
    throw new Error("Nexa no responde.");
  }
  const datos = await respuesta.json().catch(() => null);
  if (!respuesta.ok) throw new Error(datos?.error ?? "Nexa no responde.");
  const limpia = limpiarRespuesta(datos);
  if (!limpia) throw new Error("Nexa devolvió una respuesta que no se puede mostrar.");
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
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState("");
  const [borrados, setBorrados] = useState(false);
  const dibujos = useRef<ReturnType<typeof crearDibujosChat>>(null);
  const control = useRef<AbortController>(null);
  const fin = useRef<HTMLDivElement>(null);

  const ultimo = turnos.at(-1);
  const trazos = ultimo && !borrados ? dibujosHasta(ultimo.pasos, visibles) : [];
  const clave = JSON.stringify(trazos); // Se repinta solo si cambian los dibujos, no con cada letra escrita.

  // Los precios y las zonas de un mercado no sirven en otro: se empieza de cero.
  useEffect(() => {
    control.current?.abort();
    setTurnos([]);
    setVisibles(0);
    setError("");
    setCargando(false);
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
    dibujos.current ??= crearDibujosChat(serie.current);
    dibujos.current.pintar(trazos);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- `clave` ya representa a `trazos`.
  }, [clave, serie]);

  useEffect(() => {
    fin.current?.scrollIntoView?.({ block: "nearest" });
  }, [turnos, visibles, cargando, error]);

  async function enviar(pregunta: string) {
    if (!seleccion || cargando || !pregunta.trim()) return;
    const historial: Mensaje[] = turnos.flatMap((t) => [
      { rol: "usuario" as const, texto: t.pregunta },
      { rol: "nexa" as const, texto: textoDeNexa(t.pasos) },
    ]);
    control.current?.abort();
    const actual = new AbortController();
    control.current = actual;
    setCargando(true);
    setError("");
    try {
      const respuesta = await preguntarANexa(armarPeticion(seleccion, pregunta, historial, operacion, modelo), actual.signal);
      if (actual.signal.aborted) return;
      setTurnos((antes) => [
        ...antes,
        {
          pregunta: pregunta.trim(),
          pasos: respuesta.pasos,
          proveedor: respuesta.proveedor,
          modelo: respuesta.modelo,
          deReserva: respuesta.de_reserva,
          sinFormato: respuesta.formato === "texto",
        },
      ]);
      setVisibles(1);
      setBorrados(false);
      setTexto("");
    } catch (fallo) {
      if (actual.signal.aborted) return;
      setError((fallo as Error).message);
    }
    setCargando(false);
  }

  return (
    <aside aria-label="Chat con Nexa">
      <h2>Chat con Nexa</h2>
      <p className="suave">
        Nexa explica lo que se ve en el gráfico. No predice ni recomienda comprar o vender: decides tú.
      </p>

      <div className="conversacion" aria-live="polite">
        {turnos.length === 0 && !cargando && !error && (
          <ul className="sugerencias">
            {SUGERENCIAS.map((s) => (
              <li key={s}>
                <button type="button" onClick={() => setTexto(s)}>
                  {s}
                </button>
              </li>
            ))}
          </ul>
        )}
        {turnos.map((turno, n) => {
          const esUltimo = n === turnos.length - 1;
          const pasos = esUltimo ? turno.pasos.slice(0, visibles) : turno.pasos;
          return (
            <section key={n} className="turno">
              <p className="tuyo">{turno.pregunta}</p>
              {pasos.map((paso, i) => (
                <p key={i} className="nexa">
                  {turno.pasos.length > 1 && <small>Paso {i + 1}. </small>}
                  {paso.texto}
                </p>
              ))}
              {esUltimo && visibles < turno.pasos.length && (
                <button type="button" onClick={() => setVisibles(visibles + 1)}>
                  Siguiente paso ({visibles} de {turno.pasos.length})
                </button>
              )}
              {esUltimo && turno.sinFormato && <small className="suave">Nexa no pudo dibujar esta respuesta.</small>}
              {turno.modelo && (
                <small className="suave">
                  Contestó {turno.proveedor ? `${turno.proveedor} · ` : ""}
                  {turno.modelo}
                  {turno.deReserva ? " (de reserva)" : ""}
                </small>
              )}
            </section>
          );
        })}
        {cargando && <p role="status">Nexa está pensando… puede tardar hasta un minuto.</p>}
        {error && (
          <p role="alert" className="error">
            {error}
          </p>
        )}
        <div ref={fin} />
      </div>

      {trazos.length > 0 && (
        <button type="button" onClick={() => setBorrados(true)}>
          Borrar los dibujos del chat
        </button>
      )}

      <form
        onSubmit={(evento) => {
          evento.preventDefault();
          void enviar(texto);
        }}
      >
        <label>
          Tu pregunta
          <textarea
            value={texto}
            maxLength={PREGUNTA_MAXIMA}
            rows={3}
            disabled={cargando}
            onChange={(e) => setTexto(e.target.value)}
          />
        </label>
        <small className="suave">
          {texto.length} de {PREGUNTA_MAXIMA}. Si hay una operación colocada, Nexa ve sus precios (nunca tu saldo).
        </small>
        <small className="suave">{AVISO_PRIVACIDAD}</small>
        <button type="submit" disabled={cargando || !texto.trim() || !seleccion}>
          Preguntar
        </button>
      </form>
    </aside>
  );
}

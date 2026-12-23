// Dictado con el reconocimiento de voz del navegador: el audio no pasa por Nexa (en Chrome va a Google).
import { useEffect, useRef, useState } from "react";

type Resultado = { results: ArrayLike<ArrayLike<{ transcript: string }>> };
type Reconocedor = {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((evento: Resultado) => void) | null;
  onerror: ((evento: { error: string }) => void) | null;
  onend: (() => void) | null;
  start(): void;
  stop(): void;
  abort(): void;
};
type Ventana = { SpeechRecognition?: new () => Reconocedor; webkitSpeechRecognition?: new () => Reconocedor };

const constructor = () => (window as Ventana).SpeechRecognition ?? (window as Ventana).webkitSpeechRecognition;

const FALLOS: Record<string, string> = {
  "not-allowed": "No hay permiso para usar el micrófono. Actívalo en los ajustes del navegador.",
  "service-not-allowed": "El navegador no permite dictar aquí. Escribe tu pregunta.",
  "no-speech": "No se ha oído nada. Pulsa el micrófono y vuelve a hablar.",
  "audio-capture": "No se encuentra ningún micrófono.",
  network: "El dictado necesita conexión a internet.",
};

/** `alOir` recibe todo lo oído desde que se empezó a dictar. */
export function useDictado(alOir: (oido: string) => void) {
  const [disponible, setDisponible] = useState(false);
  const [escuchando, setEscuchando] = useState(false);
  const [fallo, setFallo] = useState("");
  const actual = useRef<Reconocedor>(null);
  const oir = useRef(alOir);
  oir.current = alOir;

  useEffect(() => {
    setDisponible(Boolean(constructor()));
    return () => actual.current?.abort();
  }, []);

  function cortar() {
    if (actual.current) actual.current.onresult = null; // Lo que llegue después ya no se escribe.
    actual.current?.abort();
    actual.current = null;
    setEscuchando(false);
  }

  function empezar() {
    const Clase = constructor();
    if (!Clase) return;
    cortar();
    setFallo("");
    const reconocedor = new Clase();
    reconocedor.lang = "es-ES";
    reconocedor.continuous = true;
    reconocedor.interimResults = true;
    reconocedor.onresult = ({ results }) => oir.current(Array.from(results, (r) => r[0].transcript).join(""));
    reconocedor.onerror = ({ error }) => {
      if (error !== "aborted") setFallo(FALLOS[error] ?? "No se ha podido dictar. Escribe tu pregunta.");
    };
    reconocedor.onend = () => actual.current === reconocedor && setEscuchando(false);
    actual.current = reconocedor;
    reconocedor.start();
    setEscuchando(true);
  }

  return { disponible, escuchando, fallo, empezar, parar: () => actual.current?.stop(), cortar };
}

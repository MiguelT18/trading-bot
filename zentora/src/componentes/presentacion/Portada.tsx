"use client";

// La primera pantalla: el vídeo con su reproductor propio y el desplazamiento bloqueado hasta verlo o saltarlo.
import { Captions, ChevronDown, Maximize, Pause, Play, RotateCcw, SkipForward, Volume2, VolumeX } from "lucide-react";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import Logo from "@/componentes/Logo";
import { bloquea, crearPuerta, cuentaComoVisto, puedeSaltar, VISTO } from "@/lib/puerta";

import css from "./inicio.module.css";
import Neon from "./Neon";
import Red from "./Red";
import { useFuera } from "./useFuera";

const reloj = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

function yaVisto() {
  try {
    return sessionStorage.getItem(VISTO) === "1";
  } catch {
    return false;
  }
}

/** null hasta saber, ya en el navegador, si se bloquea: así nada asoma y desaparece. */
type Props = { bloqueado: boolean | null; alBloquear: (bloqueado: boolean) => void };

export default function Portada({ bloqueado, alBloquear }: Props) {
  const zona = useFuera<HTMLElement>();
  const pantalla = useRef<HTMLDivElement>(null);
  const video = useRef<HTMLVideoElement>(null);
  const puerta = useRef<ReturnType<typeof crearPuerta>>(null);
  const [segundo, setSegundo] = useState(0);
  const [duracion, setDuracion] = useState(0);
  const [sonando, setSonando] = useState(false);
  const [empezado, setEmpezado] = useState(false);
  const [acabado, setAcabado] = useState(false);
  const [mudo, setMudo] = useState(true);
  const [subtitulos, setSubtitulos] = useState(true);
  const [aviso, setAviso] = useState(false);
  const [frase, setFrase] = useState("");
  const pista = useRef<HTMLTrackElement>(null);
  const quiere = useRef(false); // Se está viendo: nadie lo paró ni lo saltó.
  const conFoco = useRef(false);
  const abierta = bloqueado === false;
  const libre = abierta || puedeSaltar(segundo, duracion);

  useEffect(() => {
    const v = video.current!;
    v.muted = true;
    if (v.duration) setDuracion(v.duration);
    const actual = crearPuerta((motivo) => {
      alBloquear(false);
      if (!cuentaComoVisto(motivo)) return;
      try {
        sessionStorage.setItem(VISTO, "1");
      } catch {
        // Sin almacenamiento, la próxima carga vuelve a empezar por el vídeo.
      }
    });
    puerta.current = actual;
    delete document.documentElement.dataset.previa; // Desde aquí manda la app.
    const reducido = matchMedia("(prefers-reduced-motion: reduce)").matches;
    // En pantallas estrechas los subtítulos taparían el vídeo: se activan con su botón.
    if (matchMedia("(max-width: 30rem)").matches) setSubtitulos(false);
    const pagina = zona.current!.parentElement!;
    const usando = pagina.scrollTop > 0 || pagina.contains(document.activeElement);
    const entrada = { reducido, visto: yaVisto(), ancla: location.hash, usando, alto: innerHeight };
    if (!bloquea(entrada)) return alBloquear(false);
    alBloquear(true);
    actual.esperar();
    if (v.error) actual.abrir("fallo");
    else
      (quiere.current = true), v.play().catch((error: DOMException) => {
        if (error.name !== "AbortError") actual.abrir("fallo");
      });
    const visibilidad = () => {
      if (document.hidden) actual.quieto();
      else if (quiere.current && !v.ended) {
        actual.esperar();
        void v.play().catch(() => actual.abrir("fallo"));
      }
    };
    document.addEventListener("visibilitychange", visibilidad);
    return () => {
      actual.quieto();
      document.removeEventListener("visibilitychange", visibilidad);
    };
  }, [alBloquear, zona]);

  // Los subtítulos se dibujan aquí: los del navegador tapaban los mandos o cortaban la frase.
  useEffect(() => {
    const texto = pista.current!.track;
    texto.mode = "hidden"; // Carga las frases y avisa de cuál toca, sin dibujarla.
    const leer = () => setFrase((texto.activeCues?.[0] as VTTCue | undefined)?.text ?? "");
    texto.addEventListener("cuechange", leer);
    return () => texto.removeEventListener("cuechange", leer);
  }, []);

  // El botón grande y los mandos se sustituyen entre sí: que el foco del teclado no se pierda por el camino.
  const recordarFoco = () => (conFoco.current = !!pantalla.current?.contains(document.activeElement));
  const reproducir = () => {
    recordarFoco();
    quiere.current = true;
    setAcabado(false);
    void video.current!.play().catch(() => puerta.current?.abrir("fallo"));
  };
  const alternar = () => {
    const v = video.current!;
    if (v.paused) return reproducir();
    puerta.current?.quieto();
    quiere.current = false;
    v.pause();
  };
  const terminar = (motivo: "fin" | "saltar") => {
    recordarFoco();
    quiere.current = false;
    video.current!.pause();
    setAcabado(true);
    puerta.current?.abrir(motivo);
  };
  const saltar = () => {
    if (libre) return terminar("saltar");
    setAviso(true);
    setTimeout(() => setAviso(false), 2500);
  };
  const aLaLista = (evento: React.MouseEvent) => {
    if (evento.ctrlKey || evento.metaKey || evento.shiftKey) return; // Abrir en otra pestaña o ventana.
    evento.preventDefault();
    quiere.current = false;
    puerta.current?.abrir("enlace");
    video.current?.pause();
    // Tras el siguiente pintado, cuando la sección ya no está inerte.
    requestAnimationFrame(() => {
      document.getElementById("lista")?.scrollIntoView();
      document.getElementById("nombre")?.focus({ preventScroll: true });
    });
  };
  const ampliar = () => {
    const movil = video.current as (HTMLVideoElement & { webkitEnterFullscreen?: () => void }) | null;
    if (pantalla.current?.requestFullscreen) void pantalla.current.requestFullscreen().catch(() => {});
    else movil?.webkitEnterFullscreen?.();
  };
  const parado = !sonando && (acabado || (!empezado && abierta));
  useEffect(() => {
    if (!conFoco.current) return;
    conFoco.current = false;
    pantalla.current?.querySelector("button")?.focus({ preventScroll: true });
  }, [parado]);

  return (
    <header ref={zona} className={css.portada}>
      <Red />
      <nav className={css.barra}>
        <span className={css.logo}>
          <Logo />
        </span>
        <Link href="/auth">Iniciar sesión</Link>
      </nav>

      <div className={css.centro}>
        <h1>Antes de operar, mira lo que arriesgas</h1>
        <div className={css.marco}>
          <Neon video />
          <div ref={pantalla} className={css.pantalla}>
            <video
              ref={video}
              src="/vsl/zentora.mp4"
              poster="/vsl/poster.jpg"
              preload="auto"
              muted={mudo}
              playsInline
              onClick={alternar}
              onPlay={() => {
                setSonando(true);
                setEmpezado(true);
                puerta.current?.esperar();
              }}
              onPause={() => setSonando(false)}
              onTimeUpdate={(e) => {
                setSegundo(e.currentTarget.currentTime);
                if (!e.currentTarget.paused) puerta.current?.esperar();
              }}
              onDurationChange={(e) => setDuracion(e.currentTarget.duration)}
              onEnded={() => terminar("fin")}
              onError={() => puerta.current?.abrir("fallo")}
            >
              <track ref={pista} kind="captions" src="/vsl/zentora.vtt" srcLang="es" label="Español" />
            </video>
            {/* Parado no hay voz que subtitular: el texto solo taparía la imagen. */}
            {subtitulos && sonando && frase && <p className={css.voz}>{frase}</p>}

            {parado ? (
              <button type="button" className={css.grande} onClick={() => {
                  video.current!.currentTime = 0;
                  reproducir();
                }}>
                <span>{empezado ? <RotateCcw size={30} aria-hidden /> : <Play size={30} fill="currentColor" aria-hidden />}</span>
                {empezado ? "Ver otra vez" : "Ver la presentación"}
              </button>
            ) : (
              <div className={css.mandos}>
                <div className={css.linea}>
                  <input
                    type="range"
                    aria-label="Momento del vídeo"
                    aria-valuetext={`${reloj(segundo)} de ${reloj(duracion)}`}
                    min={0}
                    max={duracion || 1}
                    step={0.1}
                    value={segundo}
                    disabled={!abierta}
                    style={{ "--hecho": `${(segundo / (duracion || 1)) * 100}%` } as React.CSSProperties}
                    onChange={(e) => (video.current!.currentTime = Number(e.target.value))}
                  />
                  {!abierta && <i aria-hidden />}
                </div>
                <div className={css.fila}>
                  <button type="button" aria-label={sonando ? "Pausar" : "Reproducir"} onClick={alternar}>
                    {sonando ? <Pause size={22} fill="currentColor" aria-hidden /> : <Play size={22} fill="currentColor" aria-hidden />}
                  </button>
                  <button
                    type="button"
                    aria-label={libre ? "Saltar" : "Saltar (se activa al ver la mitad)"}
                    aria-disabled={!libre}
                    title={libre ? "Saltar" : "Saltar se activa a la mitad"}
                    onClick={saltar}
                  >
                    <SkipForward size={22} fill="currentColor" aria-hidden />
                  </button>
                  <button type="button" aria-label={mudo ? "Activar el sonido" : "Silenciar"} onClick={() => setMudo(!mudo)}>
                    {mudo ? <VolumeX size={22} aria-hidden /> : <Volume2 size={22} aria-hidden />}
                  </button>
                  <span className={css.tiempo}>
                    {reloj(segundo)} / {reloj(duracion)}
                  </span>
                  <button type="button" aria-label="Subtítulos" aria-pressed={subtitulos} onClick={() => setSubtitulos(!subtitulos)}>
                    <Captions size={22} aria-hidden />
                  </button>
                  <button type="button" aria-label="Pantalla completa" onClick={ampliar}>
                    <Maximize size={22} aria-hidden />
                  </button>
                </div>
                <p className={css.globo} role="status">
                  {aviso && !libre ? "Saltar se activa a la mitad" : ""}
                </p>
              </div>
            )}
          </div>
        </div>
        <div className={css.bajo}>
          <p>Tu gráfico, tu riesgo y una guía que lo explica.</p>
          <a href="#lista" className={css.boton} onClick={aLaLista}>
            Unirme a la lista de espera
          </a>
        </div>
      </div>

      <p className={css.baja} data-visible={abierta || undefined} aria-hidden={!abierta}>
        Baja para ver más <ChevronDown size={18} aria-hidden />
      </p>
    </header>
  );
}

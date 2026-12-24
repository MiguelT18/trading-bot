"use client";

// El vídeo con sus propios controles: los del navegador no encajan y cambian de uno a otro.
import { Captions, Maximize, Pause, Play, Volume2, VolumeX } from "lucide-react";
import { useEffect, useState, type RefObject } from "react";

import { CAPITULOS, DURACION } from "./capitulos";
import css from "./inicio.module.css";

const reloj = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

export default function Video({ video }: { video: RefObject<HTMLVideoElement | null> }) {
  const [segundo, setSegundo] = useState(0);
  const [sonando, setSonando] = useState(false);
  const [empezado, setEmpezado] = useState(false);
  const [mudo, setMudo] = useState(false);
  const [subtitulos, setSubtitulos] = useState(true);

  useEffect(() => {
    const pista = video.current?.textTracks[0];
    // Parado en un fotograma no hay voz que subtitular: el texto solo taparía la imagen.
    if (pista) pista.mode = subtitulos && sonando ? "showing" : "hidden";
  }, [subtitulos, sonando, video]);

  const alternar = () => {
    const v = video.current;
    if (!v) return;
    if (!v.paused) return v.pause();
    if (!empezado) v.currentTime = 0; // La primera vez empieza por el principio, aunque se haya leído más abajo.
    setEmpezado(true);
    void v.play();
  };
  const saltar = (a: number) => {
    if (video.current) video.current.currentTime = a;
  };

  return (
    <>
      <div className={css.pantalla}>
        <video
          ref={video}
          src="/vsl/zentora.mp4"
          poster="/vsl/poster.jpg"
          preload="metadata"
          playsInline
          muted={mudo}
          onClick={alternar}
          onPlay={() => setSonando(true)}
          onPause={() => setSonando(false)}
          onTimeUpdate={(e) => setSegundo(e.currentTarget.currentTime)}
        >
          <track kind="captions" src="/vsl/zentora.vtt" srcLang="es" label="Español" />
        </video>
        {!sonando && (
          <button type="button" className={empezado ? css.seguir : css.empezar} onClick={alternar}>
            <Play size={22} fill="currentColor" aria-hidden />
            {empezado ? "Seguir" : `Ver la presentación (${reloj(DURACION)})`}
          </button>
        )}
      </div>

      <div className={css.controles}>
        <button type="button" aria-label={sonando ? "Pausar" : "Reproducir"} onClick={alternar}>
          {sonando ? <Pause size={18} aria-hidden /> : <Play size={18} aria-hidden />}
        </button>
        <div className={css.linea}>
          <input
            type="range"
            aria-label="Momento del vídeo"
            aria-valuetext={`${reloj(segundo)} de ${reloj(DURACION)}`}
            min={0}
            max={DURACION}
            step={0.1}
            value={segundo}
            style={{ "--hecho": `${(segundo / DURACION) * 100}%` } as React.CSSProperties}
            onChange={(e) => saltar(Number(e.target.value))}
          />
          <span className={css.marcas} aria-hidden>
            {CAPITULOS.map((c) => (
              <i key={c.id} style={{ insetInlineStart: `${(c.desde / DURACION) * 100}%` }} />
            ))}
          </span>
        </div>
        <span className={css.tiempo}>{reloj(segundo)}</span>
        <button type="button" aria-label="Silenciar" aria-pressed={mudo} onClick={() => setMudo(!mudo)}>
          {mudo ? <VolumeX size={18} aria-hidden /> : <Volume2 size={18} aria-hidden />}
        </button>
        <button type="button" aria-label="Subtítulos" aria-pressed={subtitulos} onClick={() => setSubtitulos(!subtitulos)}>
          <Captions size={18} aria-hidden />
        </button>
        <button type="button" aria-label="Pantalla completa" onClick={() => void video.current?.requestFullscreen?.()}>
          <Maximize size={18} aria-hidden />
        </button>
      </div>
    </>
  );
}

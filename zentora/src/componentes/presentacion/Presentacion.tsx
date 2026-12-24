"use client";

// El vídeo manda: ocupa la portada, al bajar se acopla a un lado y cada capítulo que se lee lo lleva a su momento.
import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import Logo from "@/componentes/Logo";

import { CAPITULOS } from "./capitulos";
import css from "./inicio.module.css";
import Video from "./Video";

type Sitio = "portada" | "lado" | "esquina";

const CIFRAS = [
  ["57", "mercados"],
  ["7", "temporalidades"],
  ["3", "cosas que dibujas tú: línea, tendencia y zona"],
  ["0", "operaciones que abre por ti"],
];

export default function Presentacion() {
  const video = useRef<HTMLVideoElement>(null);
  const hueco = useRef<HTMLDivElement>(null);
  const historia = useRef<HTMLDivElement>(null);
  const [enPortada, setEnPortada] = useState(true);
  const [enHistoria, setEnHistoria] = useState(false);
  const [actual, setActual] = useState<string>();
  const [sonando, setSonando] = useState(false);
  const sitio: Sitio = enPortada ? "portada" : enHistoria ? "lado" : sonando ? "esquina" : "portada";

  useEffect(() => {
    const v = video.current!;
    const cambia = () => setSonando(!v.paused);
    v.addEventListener("play", cambia);
    v.addEventListener("pause", cambia);
    const portada = new IntersectionObserver(([e]) => setEnPortada(e.intersectionRatio > 0.35), { threshold: [0, 0.35, 0.7] });
    portada.observe(hueco.current!);
    // Acoplado mientras los capítulos llegan hasta abajo: así no se monta sobre lo que viene después.
    const tramo = new IntersectionObserver(([e]) => setEnHistoria(e.isIntersecting), { rootMargin: "-80% 0px -18% 0px" });
    tramo.observe(historia.current!);
    // El capítulo que cruza el centro de la ventana es el que se está leyendo.
    const lectura = new IntersectionObserver(
      (vistos) => {
        for (const e of vistos) if (e.isIntersecting) setActual((e.target as HTMLElement).dataset.capitulo);
      },
      { rootMargin: "-49% 0px -49% 0px" },
    );
    historia.current!.querySelectorAll("[data-capitulo]").forEach((n) => lectura.observe(n));
    return () => {
      v.removeEventListener("play", cambia);
      v.removeEventListener("pause", cambia);
      [portada, tramo, lectura].forEach((o) => o.disconnect());
    };
  }, []);

  // Bajar mueve el vídeo: parado enseña el fotograma del capítulo; sonando, sigue desde su principio.
  useEffect(() => {
    const v = video.current;
    const capitulo = CAPITULOS.find((c) => c.id === actual);
    if (!v || !capitulo) return;
    v.currentTime = v.paused ? capitulo.muestra : capitulo.desde;
  }, [actual]);

  return (
    <main className={css.pagina}>
      <div className={css.aurora} aria-hidden />
      <div className={css.avance} aria-hidden />

      <nav className={css.barra}>
        <span className={css.logo}>
          <Logo />
        </span>
        <a href="#cuenta">Pedir cuenta</a>
        <Link href="/auth" className={css.entrar}>
          Iniciar sesión
        </Link>
      </nav>

      <header className={css.portada}>
        <h1>Antes de operar, mira lo que arriesgas</h1>
        <p>
          Zentora junta el gráfico en vivo, tu riesgo en dólares y a Nexa, una guía que te explica y dibuja lo que se ve.
        </p>
        <div ref={hueco} className={css.hueco}>
          <div className={css.escenario} data-sitio={sitio}>
            <Video video={video} />
          </div>
        </div>
      </header>

      <div ref={historia} className={css.historia}>
        {CAPITULOS.map((c) => (
          <section key={c.id} data-capitulo={c.id} data-actual={actual === c.id || undefined} className={css.capitulo}>
            <div className={css.cristal}>
              <h2>{c.titulo}</h2>
              <p>{c.texto}</p>
              <ul>
                {c.puntos.map((p) => (
                  <li key={p}>{p}</li>
                ))}
              </ul>
            </div>
          </section>
        ))}
      </div>

      <section className={css.duo} aria-labelledby="titulo-duo">
        <h2 id="titulo-duo">Zentora y Nexa</h2>
        <div className={css.pareja}>
          <article className={css.borde}>
            <h3>Zentora es la app</h3>
            <p>
              El gráfico, la ficha de riesgo, tus dibujos y tu registro de operaciones. Guarda lo que apuntas y te muestra
              cómo operas, sin juzgarlo.
            </p>
          </article>
          <article className={css.borde}>
            <h3>Nexa es quien te guía</h3>
            <p>
              Un asistente con inteligencia artificial dentro de la app. Explica lo ocurrido y lo dibuja. Si le falta un
              dato, lo dice. No da señales.
            </p>
          </article>
        </div>
        <dl className={css.cifras}>
          {CIFRAS.map(([cifra, de]) => (
            <div key={de} className={css.relieve}>
              <dt>{de}</dt>
              <dd>{cifra}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section id="cuenta" className={css.cierre} aria-labelledby="titulo-cuenta">
        <div className={css.cristal}>
          <h2 id="titulo-cuenta">El acceso es por invitación</h2>
          <p>
            Envía tu nombre completo y tu correo a quien administra Zentora. Si te acepta, recibes un usuario y una
            contraseña.
          </p>
          <Link href="/auth" className={css.accion}>
            Ya tengo cuenta: entrar
          </Link>
        </div>
        <footer>
          <p>
            Operar puede hacerte perder dinero. Zentora no es asesoramiento. <Link href="/terminos">Términos y condiciones</Link>
          </p>
        </footer>
      </section>
    </main>
  );
}

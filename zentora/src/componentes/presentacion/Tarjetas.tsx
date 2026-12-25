"use client";

// Zentora y Nexa: cada tarjeta enseña lo que hace con un dibujo de ejemplo que se traza solo.
import css from "./inicio.module.css";
import Neon from "./Neon";
import { useFuera } from "./useFuera";

// [x, mecha arriba, mecha abajo, cuerpo arriba, alto, sube]
const VELAS = [
  [20, 142, 182, 150, 18, true], [50, 120, 164, 128, 24, true], [80, 92, 138, 100, 30, true],
  [110, 90, 118, 96, 16, false], [140, 62, 112, 70, 34, true], [170, 58, 92, 66, 20, false],
  [200, 42, 82, 52, 22, true], [230, 50, 98, 62, 30, false], [260, 84, 130, 92, 30, false],
  [290, 88, 124, 96, 20, true], [320, 72, 108, 82, 18, true], [350, 78, 112, 86, 18, false],
] as const;
const PASOS = ["El precio venía subiendo.", "Arriba hay una zona: ahí se frenó.", "Si no lo ves claro, pregunta."];
const retraso = (s: number) => ({ animationDelay: `${s}s` });

export default function Tarjetas() {
  const zona = useFuera<HTMLElement>();
  return (
    <section ref={zona} className={css.duo} aria-labelledby="titulo-duo">
      <h2 id="titulo-duo">Zentora te lo muestra, Nexa te lo explica</h2>
      <div className={css.pareja}>
        <article className={css.tarjeta} tabIndex={0} aria-labelledby="titulo-zentora">
          <Neon />
          <h3 id="titulo-zentora">Zentora, tu gráfico y tu riesgo</h3>
          <p>Marca las zonas de liquidez y te dice cuánto pierdes si salta tu stop.</p>
          <div className={css.escena}>
            <svg viewBox="0 0 440 210" role="img" aria-label="Velas de ejemplo con dos zonas y una línea de stop">
              {VELAS.map(([x, arriba, abajo, y, alto, sube], i) => (
                <g key={x} className={`${css.entra} ${sube ? css.sube : css.cae}`} style={retraso(i * 0.12)}>
                  <path d={`M${x} ${arriba}V${abajo}`} />
                  <rect x={x - 5} y={y} width="10" height={alto} />
                </g>
              ))}
              {[34, 142].map((y) => (
                <g key={y} className={css.zona}>
                  <rect className={css.extiende} style={retraso(1.8)} x="0" y={y} width="440" height="20" />
                  <text className={css.entra} style={retraso(2.6)} x="396" y={y + 14}>Zona</text>
                </g>
              ))}
              <path className={`${css.stop} ${css.extiende}`} style={retraso(3.2)} d="M0 188H440" />
              <text className={`${css.rotulo} ${css.entra}`} style={retraso(3.8)} x="8" y="205">
                Stop: aquí se ve cuánto pierdes
              </text>
            </svg>
          </div>
          <small>Las zonas no son puntos de entrada. Gráfico de ejemplo.</small>
        </article>

        <article className={css.tarjeta} tabIndex={0} aria-labelledby="titulo-nexa">
          <Neon />
          <h3 id="titulo-nexa">Nexa, tu guía en el gráfico</h3>
          <p>Explica paso a paso lo que ya ocurrió y lo dibuja. No da señales.</p>
          <div className={css.escena}>
            <svg viewBox="0 0 440 120" role="img" aria-label="Precio de ejemplo con una línea de tendencia y una zona">
              <defs>
                <clipPath id="trazo-tendencia">
                  <rect className={css.extiende} style={retraso(0.6)} x="0" y="0" width="260" height="120" />
                </clipPath>
              </defs>
              <path className={css.precio} d="M10 100 45 82 70 90 110 60 135 72 180 40 215 58 250 28 285 66 320 50 355 74 390 56 430 62" />
              <path className={css.tendencia} d="M10 108 250 40" clipPath="url(#trazo-tendencia)" />
              <rect className={`${css.marca} ${css.extiende}`} style={retraso(2.4)} x="230" y="20" width="200" height="18" />
              <circle className={`${css.punto} ${css.entra}`} style={retraso(3)} cx="250" cy="28" r="7" />
            </svg>
            <ol>
              {PASOS.map((paso, i) => (
                <li key={paso} className={css.paso} style={retraso(0.6 + i * 1.8)}>
                  <b aria-hidden>{i + 1}</b>
                  {paso}
                </li>
              ))}
            </ol>
          </div>
          <small>Explicación de ejemplo.</small>
        </article>
      </div>
    </section>
  );
}

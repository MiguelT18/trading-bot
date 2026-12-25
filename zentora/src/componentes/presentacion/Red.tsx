"use client";

// El fondo de la portada: puntos que se mueven despacio y se unen con los cercanos, como una telaraña.
import { useEffect, useRef } from "react";

import css from "./inicio.module.css";

const CERCA = 150; // Píxeles hasta los que dos puntos se unen.
const VELOCIDAD = 9; // Píxeles por segundo, como mucho.
const azar = (a: number, b: number) => a + Math.random() * (b - a);

export default function Red() {
  const lienzo = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const nodo = lienzo.current!;
    const pincel = nodo.getContext("2d")!;
    const estilo = getComputedStyle(nodo);
    const lavanda = estilo.getPropertyValue("--acento").trim();
    const jade = estilo.getPropertyValue("--jade").trim();
    const quieto = matchMedia("(prefers-reduced-motion: reduce)").matches;
    let puntos: { x: number; y: number; vx: number; vy: number; r: number; color: string }[] = [];
    let ancho = 0;
    let alto = 0;
    let cuadro = 0;
    let antes = 0;

    const pintar = () => {
      pincel.clearRect(0, 0, ancho, alto);
      pincel.lineWidth = 1;
      pincel.strokeStyle = lavanda;
      puntos.forEach((a, i) => {
        for (const b of puntos.slice(i + 1)) {
          const lejos = Math.hypot(a.x - b.x, a.y - b.y);
          if (lejos >= CERCA) continue;
          pincel.globalAlpha = 0.28 * (1 - lejos / CERCA);
          pincel.beginPath();
          pincel.moveTo(a.x, a.y);
          pincel.lineTo(b.x, b.y);
          pincel.stroke();
        }
      });
      pincel.globalAlpha = 0.6;
      for (const p of puntos) {
        pincel.fillStyle = p.color;
        pincel.beginPath();
        pincel.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        pincel.fill();
      }
    };

    const medir = () => {
      const escala = Math.min(devicePixelRatio, 2);
      ancho = nodo.clientWidth;
      alto = nodo.clientHeight;
      nodo.width = ancho * escala;
      nodo.height = alto * escala;
      pincel.setTransform(escala, 0, 0, escala, 0, 0);
      puntos = Array.from({ length: Math.min(110, Math.round((ancho * alto) / 11000)) }, (_, i) => ({
        x: azar(0, ancho),
        y: azar(0, alto),
        vx: azar(-VELOCIDAD, VELOCIDAD),
        vy: azar(-VELOCIDAD, VELOCIDAD),
        r: azar(1, 2.2),
        color: i % 4 === 0 ? jade : lavanda,
      }));
      pintar();
    };

    const mover = (ahora: number) => {
      cuadro = requestAnimationFrame(mover);
      const paso = Math.min(ahora - antes, 100) / 1000;
      if (paso < 1 / 31) return; // 30 por segundo bastan para algo tan lento.
      antes = ahora;
      for (const p of puntos) {
        p.x += p.vx * paso;
        p.y += p.vy * paso;
        if (p.x < 0 || p.x > ancho) p.vx = p.x < 0 ? Math.abs(p.vx) : -Math.abs(p.vx);
        if (p.y < 0 || p.y > alto) p.vy = p.y < 0 ? Math.abs(p.vy) : -Math.abs(p.vy);
      }
      pintar();
    };

    const tamano = new ResizeObserver(medir);
    tamano.observe(nodo);
    // Fuera de pantalla no se gasta nada.
    const vista = new IntersectionObserver(([e]) => {
      cancelAnimationFrame(cuadro);
      if (e.isIntersecting && !quieto) cuadro = requestAnimationFrame(mover);
    });
    vista.observe(nodo);
    return () => {
      cancelAnimationFrame(cuadro);
      tamano.disconnect();
      vista.disconnect();
    };
  }, []);

  return <canvas ref={lienzo} className={css.red} aria-hidden="true" />;
}

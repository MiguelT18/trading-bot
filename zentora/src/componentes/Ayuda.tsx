"use client";

// El botón de información: se abre al pasar el ratón, al enfocar con el teclado y al tocar.
import { Info } from "lucide-react";
import { useEffect, useId, useLayoutEffect, useRef, useState, type PointerEvent, type ReactNode } from "react";

import { situar } from "@/lib/posicion";

const PAUSA_MS = 150; // Para llegar con el ratón del botón al texto sin que se cierre.

export default function Ayuda({ nombre, children }: { nombre: string; children: ReactNode }) {
  const [raton, setRaton] = useState(false);
  const [foco, setFoco] = useState(false);
  const [fijada, setFijada] = useState(false); // Abierta con un toque o un clic.
  const abierta = raton || foco || fijada;
  const caja = useRef<HTMLSpanElement>(null);
  const texto = useRef<HTMLSpanElement>(null);
  const salida = useRef<ReturnType<typeof setTimeout>>(undefined);
  const id = useId();

  const cerrar = () => {
    clearTimeout(salida.current);
    setRaton(false);
    setFoco(false);
    setFijada(false);
  };

  useEffect(() => () => clearTimeout(salida.current), []);

  // El texto va en la capa superior del navegador: ninguna caja con desplazamiento lo puede recortar.
  useLayoutEffect(() => {
    if (!abierta) return;
    const ayuda = texto.current!;
    const colocar = () => {
      const boton = caja.current!.firstElementChild!.getBoundingClientRect();
      const { offsetWidth: ancho, offsetHeight: alto } = ayuda;
      const { x, y } = situar(boton, { ancho, alto }, { ancho: innerWidth, alto: innerHeight });
      ayuda.style.left = `${x}px`;
      ayuda.style.top = `${y}px`;
    };
    ayuda.showPopover();
    colocar();
    addEventListener("scroll", colocar, true);
    addEventListener("resize", colocar);
    return () => {
      removeEventListener("scroll", colocar, true);
      removeEventListener("resize", colocar);
      ayuda.hidePopover();
    };
  }, [abierta]);

  useEffect(() => {
    if (!abierta) return;
    const fuera = (e: Event) => !caja.current!.contains(e.target as Node) && cerrar();
    const escape = (e: globalThis.KeyboardEvent) => {
      if (e.key !== "Escape") return;
      e.stopPropagation(); // Dentro de un emergente, Escape cierra primero la ayuda.
      cerrar();
    };
    document.addEventListener("pointerdown", fuera, true);
    addEventListener("keydown", escape, true);
    return () => {
      document.removeEventListener("pointerdown", fuera, true);
      removeEventListener("keydown", escape, true);
    };
  }, [abierta]);

  const entrar = (e: PointerEvent) => {
    if (e.pointerType !== "mouse") return; // Un toque lo resuelve el clic.
    clearTimeout(salida.current);
    setRaton(true);
  };
  const salir = (e: PointerEvent) => {
    if (e.pointerType === "mouse") salida.current = setTimeout(() => setRaton(false), PAUSA_MS);
  };

  return (
    <span ref={caja} onPointerEnter={entrar} onPointerLeave={salir}>
      <button
        type="button"
        className="info"
        aria-label={nombre}
        aria-expanded={abierta}
        aria-controls={id}
        onFocus={(e) => setFoco(e.currentTarget.matches(":focus-visible"))}
        onBlur={cerrar}
        onClick={() => (fijada ? cerrar() : setFijada(true))}
      >
        <Info size={15} aria-hidden />
      </button>
      {/* Siempre en la página, justo después del botón, para que se lea a continuación. */}
      <span ref={texto} id={id} role="tooltip" className="info-texto" popover="manual" onPointerDown={(e) => e.preventDefault()}>
        {children}
      </span>
    </span>
  );
}

"use client";

// Los tres paneles: al lado del gráfico (plegable y de ancho ajustable) o en una hoja inferior deslizable.
import { MessageCircle, PanelRightClose, PanelRightOpen, SlidersHorizontal, Target } from "lucide-react";
import { useEffect, useRef, useState, type CSSProperties, type KeyboardEvent, type PointerEvent, type ReactNode } from "react";
import { Button, Tab, TabList, TabPanel, TabPanels, Tabs } from "react-aria-components";

import { useAmplia } from "@/lib/disposicion";

const PESTANAS = [
  ["ficha", "Operación", Target],
  ["chat", "Nexa", MessageCircle],
  ["ajustes", "Ajustes", SlidersHorizontal],
] as const;
export type Pestana = (typeof PESTANAS)[number][0];

type Alto = "cerrado" | "medio" | "entero";
const ALTOS: Alto[] = ["cerrado", "medio", "entero"];
const ANCHO = { minimo: 320, maximo: 560, inicial: 368, paso: 16 };
const GRAFICO_MINIMO_PX = 560;

export default function Panel({
  pestana,
  alElegir,
  resumen,
  paneles,
}: {
  pestana: Pestana;
  alElegir: (pestana: Pestana) => void;
  resumen: ReactNode;
  paneles: Record<Pestana, ReactNode>;
}) {
  const amplia = useAmplia();
  const [ancho, setAncho] = useState(ANCHO.inicial);
  const [plegado, setPlegado] = useState(false);
  const [alto, setAlto] = useState<Alto>("cerrado");
  const hoja = useRef<HTMLElement>(null);
  const tirando = useRef<{ y: number; alto: number; movido: boolean }>(null);

  useEffect(() => {
    const guardado = Number(localStorage.getItem("zentora-ancho"));
    if (guardado >= ANCHO.minimo && guardado <= ANCHO.maximo) setAncho(guardado);
  }, []);

  function ajustar(nuevo: number) {
    const tope = Math.max(ANCHO.minimo, Math.min(ANCHO.maximo, innerWidth - GRAFICO_MINIMO_PX));
    const valido = Math.round(Math.min(tope, Math.max(ANCHO.minimo, nuevo)));
    setAncho(valido);
    localStorage.setItem("zentora-ancho", String(valido));
  }

  const abrir = () => {
    setPlegado(false);
    setAlto((antes) => (antes === "cerrado" ? "medio" : antes));
  };

  const teclasAncho = (e: KeyboardEvent) => {
    const nuevo = { ArrowLeft: ancho + ANCHO.paso, ArrowRight: ancho - ANCHO.paso, Home: ANCHO.maximo, End: ANCHO.minimo }[e.key];
    if (nuevo === undefined) return;
    e.preventDefault();
    ajustar(nuevo);
  };

  // La hoja se arrastra del asa y al soltar se queda en el alto más cercano.
  const tirar = (e: PointerEvent<HTMLButtonElement>) => {
    e.currentTarget.setPointerCapture(e.pointerId);
    tirando.current = { y: e.clientY, alto: hoja.current!.offsetHeight, movido: false };
  };
  const arrastrar = (e: PointerEvent) => {
    const inicio = tirando.current;
    if (!inicio || (!inicio.movido && Math.abs(e.clientY - inicio.y) < 6)) return;
    inicio.movido = true;
    hoja.current!.style.height = `${inicio.alto + inicio.y - e.clientY}px`;
  };
  const soltar = () => {
    const inicio = tirando.current;
    if (!inicio) return;
    if (!inicio.movido) return void (tirando.current = null); // Un toque: lo resuelve onClick.
    const parte = hoja.current!.offsetHeight / innerHeight;
    hoja.current!.style.height = "";
    setAlto(parte < 0.35 ? "cerrado" : parte < 0.75 ? "medio" : "entero");
    setTimeout(() => (tirando.current = null)); // Para que el clic que sigue no vuelva a cambiarlo.
  };
  const pulsarAsa = () => {
    if (!tirando.current?.movido) setAlto(ALTOS[(ALTOS.indexOf(alto) + 1) % ALTOS.length]);
  };
  const teclasAsa = (e: KeyboardEvent) => {
    const paso = { ArrowUp: 1, ArrowDown: -1 }[e.key];
    if (paso === undefined) return;
    e.preventDefault();
    setAlto(ALTOS[Math.min(2, Math.max(0, ALTOS.indexOf(alto) + paso))]);
  };

  const lista = (
    <div className="barra-pestanas" onClick={(e) => (e.target as Element).closest('[role="tab"]') && abrir()}>
      <TabList aria-label="Paneles" className="pestanas">
        {PESTANAS.map(([clave, texto, Icono]) => (
          <Tab key={clave} id={clave} className="pestana">
            <Icono size={18} aria-hidden />
            <span>{texto}</span>
          </Tab>
        ))}
      </TabList>
      {amplia && (
        <Button
          className="icono"
          aria-label={plegado ? "Mostrar el panel" : "Plegar el panel"}
          onPress={() => setPlegado(!plegado)}
        >
          {plegado ? <PanelRightOpen size={18} /> : <PanelRightClose size={18} />}
        </Button>
      )}
    </div>
  );
  // Los paneles siguen montados: ni al cambiar de pestaña ni al girar se pierde la conversación o la operación.
  const contenido = (
    <TabPanels className="contenido">
      {PESTANAS.map(([clave]) => (
        <TabPanel key={clave} id={clave} shouldForceMount className="hoja-panel">
          {paneles[clave]}
        </TabPanel>
      ))}
    </TabPanels>
  );

  return (
    <section
      ref={hoja}
      className="panel"
      aria-label="Paneles"
      data-plegado={plegado || undefined}
      data-alto={alto}
      style={{ "--ancho": `${ancho}px` } as CSSProperties}
    >
      {amplia ? (
        !plegado && (
          <div
            role="separator"
            aria-orientation="vertical"
            aria-label="Ancho del panel"
            aria-valuemin={ANCHO.minimo}
            aria-valuemax={ANCHO.maximo}
            aria-valuenow={ancho}
            tabIndex={0}
            className="separador"
            onKeyDown={teclasAncho}
            onPointerDown={(e) => e.currentTarget.setPointerCapture(e.pointerId)}
            onPointerMove={(e) =>
              e.currentTarget.hasPointerCapture(e.pointerId) && ajustar(hoja.current!.getBoundingClientRect().right - e.clientX)
            }
          />
        )
      ) : (
        <>
          <button
            type="button"
            className="asa"
            aria-label={alto === "entero" ? "Cerrar el panel" : "Ampliar el panel"}
            aria-expanded={alto !== "cerrado"}
            onPointerDown={tirar}
            onPointerMove={arrastrar}
            onPointerUp={soltar}
            onPointerCancel={soltar}
            onClick={pulsarAsa}
            onKeyDown={teclasAsa}
          />
          {alto === "cerrado" && <div className="resumen">{resumen}</div>}
        </>
      )}
      <Tabs className="pestanas-y-paneles" selectedKey={pestana} onSelectionChange={(clave) => alElegir(clave as Pestana)}>
        {/* React Aria pide las pestañas antes que los paneles; en compacta, el CSS las baja. */}
        {lista}
        {contenido}
      </Tabs>
    </section>
  );
}

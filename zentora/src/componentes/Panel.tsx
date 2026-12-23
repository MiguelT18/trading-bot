"use client";

// Los paneles (el de perfil, solo con sesión): al lado del gráfico (plegable y de ancho ajustable) o en una hoja inferior deslizable.
import { MessageCircle, PanelRightClose, PanelRightOpen, SlidersHorizontal, Target, UserRound } from "lucide-react";
import { useEffect, useRef, useState, type CSSProperties, type KeyboardEvent, type PointerEvent, type ReactNode } from "react";
import { Button, Tab, TabList, TabPanel, TabPanels, Tabs } from "react-aria-components";

import { useAmplia } from "@/lib/disposicion";
import { siNo, useGuardado } from "@/lib/guardado";

const PESTANAS = [
  ["ficha", "Operación", Target],
  ["chat", "Nexa", MessageCircle],
  ["perfil", "Perfil", UserRound],
  ["ajustes", "Ajustes", SlidersHorizontal],
] as const;
export type Pestana = (typeof PESTANAS)[number][0];

type Alto = "cerrado" | "medio" | "entero";
const ALTOS: Alto[] = ["cerrado", "medio", "entero"];
const ANCHO = { minimo: 320, maximo: 560, inicial: 368, paso: 16 };
const GRAFICO_MINIMO_PX = 560;
const MARGEN_ARRIBA_PX = 8; // Lo mismo que deja la hoja abierta del todo en globals.css.

export default function Panel({
  pestana,
  alElegir,
  resumen,
  paneles,
  pedida,
}: {
  pestana: Pestana;
  alElegir: (pestana: Pestana) => void;
  resumen: ReactNode;
  paneles: Record<Exclude<Pestana, "perfil">, ReactNode> & { perfil?: ReactNode };
  pedida?: { clave: Pestana }; // Desde el menú de la cuenta: se abre aunque el panel esté plegado o la hoja cerrada.
}) {
  const amplia = useAmplia();
  const visibles = PESTANAS.filter(([clave]) => paneles[clave] !== undefined);
  // Si se recordaba «Perfil» y ya no hay sesión, se vuelve a la operación.
  const elegida = paneles[pestana] === undefined ? "ficha" : pestana;
  const [ancho, setAncho] = useState(ANCHO.inicial);
  const [plegado, setPlegado] = useGuardado("zentora-plegado", false, siNo);
  const [alto, setAlto] = useState<Alto>("cerrado");
  const hoja = useRef<HTMLElement>(null);
  const tirando = useRef<{ y: number; alto: number; movido: boolean }>(null);
  const altoCerrado = useRef(0); // El tope de abajo al arrastrar.

  useEffect(() => {
    if (!amplia && alto === "cerrado") altoCerrado.current = hoja.current!.offsetHeight;
  });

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

  // La conversación necesita toda la pantalla; los otros paneles se ven con el gráfico encima.
  const abrir = (clave: Pestana) => {
    if (plegado) setPlegado(false);
    setAlto((antes) => (clave === "chat" ? "entero" : antes === "cerrado" ? "medio" : antes));
  };

  useEffect(() => {
    if (pedida) abrir(pedida.clave);
  }, [pedida]);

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
    if (!inicio.movido && alto === "cerrado") setAlto("medio"); // Para que se vea el contenido al subir.
    inicio.movido = true;
    // Ni por debajo de cerrado ni por encima de abierto del todo.
    const nuevo = Math.min(innerHeight - MARGEN_ARRIBA_PX, Math.max(altoCerrado.current, inicio.alto + inicio.y - e.clientY));
    hoja.current!.style.height = `${nuevo}px`;
    hoja.current!.dataset.tirando = ""; // Anclada abajo mientras dura: si no, se saldría por abajo.
  };
  const soltar = () => {
    const inicio = tirando.current;
    if (!inicio) return;
    if (!inicio.movido) return void (tirando.current = null); // Un toque: lo resuelve onClick.
    const parte = hoja.current!.offsetHeight / innerHeight;
    hoja.current!.style.height = "";
    delete hoja.current!.dataset.tirando;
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
    <div className="barra-pestanas" onClickCapture={(e) => {
      const pulsada = (e.target as Element).closest('[role="tab"]')?.querySelector<HTMLElement>("[data-clave]");
      if (pulsada) abrir(pulsada.dataset.clave as Pestana);
    }}>
      <TabList aria-label="Paneles" className="pestanas">
        {visibles.map(([clave, texto, Icono]) => (
          <Tab key={clave} id={clave} className="pestana">
            <Icono size={18} aria-hidden />
            <span data-clave={clave}>{texto}</span>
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
      {visibles.map(([clave]) => (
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
      // «Ver en el gráfico» baja la hoja para que se vea lo dibujado.
      onClickCapture={(e) => !amplia && (e.target as Element).closest("[data-ver-grafico]") && setAlto("medio")}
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
      <Tabs
        className="pestanas-y-paneles"
        selectedKey={elegida}
        onSelectionChange={(clave) => {
          alElegir(clave as Pestana);
          if (clave === "chat") abrir("chat"); // También al llegar con el teclado.
        }}
      >
        {/* React Aria pide las pestañas antes que los paneles; en compacta, el CSS las baja. */}
        {lista}
        {contenido}
      </Tabs>
    </section>
  );
}

"use client";

// Las herramientas de dibujo del trader: el botón «Dibujar», la barra de la herramienta o del dibujo elegido y
// lo que se guarda en el navegador, por mercado.
import { Minus, PencilLine, RectangleHorizontal, Trash2, TrendingUp, Undo2, X } from "lucide-react";
import { useEffect, useState, type RefObject } from "react";
import { Button, DialogTrigger, Input, Label, NumberField } from "react-aria-components";

import type { Capa } from "@/capa/grafico";
import BotonIcono from "@/componentes/BotonIcono";
import Emergente from "@/componentes/Emergente";
import { precio } from "@/lib/formato";
import { esDeshacer } from "@/lib/pasos";
import {
  aplicar,
  leerTrazos,
  puntosDePartida,
  TIPOS_TRAZO,
  TRAZOS_MAXIMOS,
  type Cambio,
  type Historia,
  type Punto,
  type TipoTrazo,
  type Trazo,
} from "@/lib/trazos";

const ICONOS = { horizontal: Minus, tendencia: TrendingUp, zona: RectangleHorizontal };
const NOMBRES_CORTOS = { horizontal: "Horizontal", tendencia: "Tendencia", zona: "Zona" };
// Las herramientas se agrupan por lo que ponen; las nuevas entran en su categoría.
const CATEGORIAS: { nombre: string; tipos: TipoTrazo[] }[] = [
  { nombre: "Líneas", tipos: ["horizontal", "tendencia"] },
  { nombre: "Áreas", tipos: ["zona"] },
];
const VACIA: Historia = { trazos: [], pasados: [] };
const clave = (mercado: string) => `zentora-dibujos:${mercado}`;
const nuevoId = () => `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 6)}`;

export function useDibujos(mercado: string | undefined, capa: RefObject<Capa | null>) {
  const [guardado, setGuardado] = useState<{ mercado?: string; historia: Historia }>({ historia: VACIA });
  const [herramienta, setHerramienta] = useState<TipoTrazo>();
  const [elegido, setElegido] = useState<string>();
  const historia = guardado.mercado === mercado ? guardado.historia : VACIA; // Nunca los de otro mercado.

  useEffect(() => {
    if (!mercado) return;
    let trazos: Trazo[] = [];
    try {
      trazos = leerTrazos(JSON.parse(localStorage.getItem(clave(mercado)) ?? "[]"));
    } catch {
      // Guardado estropeado: se empieza sin dibujos.
    }
    setGuardado({ mercado, historia: { trazos, pasados: [] } });
    setElegido(undefined);
    setHerramienta(undefined);
  }, [mercado]);

  // Otra pestaña con el mismo mercado: se toman sus cambios para no pisarlos.
  useEffect(() => {
    const alGuardar = (e: StorageEvent) => {
      if (!mercado || e.key !== clave(mercado)) return;
      try {
        const trazos = leerTrazos(JSON.parse(e.newValue ?? "[]"));
        setGuardado({ mercado, historia: { trazos, pasados: [] } });
      } catch {
        // Lo escrito por la otra no se entiende: se queda lo de esta.
      }
    };
    addEventListener("storage", alGuardar);
    return () => removeEventListener("storage", alGuardar);
  }, [mercado]);

  const cambiar = (cambio: Cambio) =>
    setGuardado((antes) => {
      if (!antes.mercado) return antes;
      const historia = aplicar(antes.historia, cambio);
      try {
        localStorage.setItem(clave(antes.mercado), JSON.stringify(historia.trazos));
      } catch {
        // Almacén lleno o bloqueado: los dibujos siguen en pantalla, solo que no se guardan.
      }
      return { mercado: antes.mercado, historia };
    });

  const poner = (tipo: TipoTrazo, puntos: Punto[]) => {
    if (puntos.length !== TIPOS_TRAZO[tipo].puntos) return;
    const id = nuevoId();
    cambiar({ accion: "poner", trazo: { id, tipo, puntos } });
    setHerramienta(undefined);
    setElegido(id);
  };

  useEffect(() => {
    capa.current?.trazos.pintar(historia.trazos, elegido, herramienta, {
      alPoner: (puntos) => herramienta && poner(herramienta, puntos),
      alCambiar: (trazo) => cambiar({ accion: "cambiar", trazo }),
      alElegir: setElegido,
    });
  });

  useEffect(() => {
    const alTeclear = (e: KeyboardEvent) => {
      // En un campo o en un diálogo, Supr no es para el gráfico.
      const escribiendo = (e.target as Element).closest?.("input, textarea, dialog, [role=dialog], [role=alertdialog]");
      if (e.key === "Escape") {
        setHerramienta(undefined);
        setElegido(undefined);
      } else if ((e.key === "Delete" || e.key === "Backspace") && elegido && !escribiendo) {
        cambiar({ accion: "borrar", id: elegido });
        setElegido(undefined);
      } else if (esDeshacer(e) && !e.defaultPrevented && historia.pasados.length > 0) {
        e.preventDefault(); // Si Nexa también tiene algo que deshacer, va antes y ya lo ha marcado.
        cambiar({ accion: "deshacer" });
      }
    };
    addEventListener("keydown", alTeclear);
    return () => removeEventListener("keydown", alTeclear);
  }, [elegido, historia.pasados.length]);

  return {
    trazos: historia.trazos,
    hayDeshacer: historia.pasados.length > 0,
    herramienta,
    elegido: historia.trazos.find((t) => t.id === elegido),
    elegirHerramienta: (tipo: TipoTrazo | undefined) => {
      setElegido(undefined);
      setHerramienta(tipo);
    },
    elegir: setElegido,
    cambiar,
    ponerSinPuntero: () => herramienta && poner(herramienta, puntosDePartida(herramienta, capa.current?.velas() ?? [])),
    copiar: (nuevos: { tipo: TipoTrazo; puntos: Punto[] }[]) =>
      nuevos.forEach((t) => cambiar({ accion: "poner", trazo: { ...t, id: nuevoId() } })),
  };
}

type Dibujos = ReturnType<typeof useDibujos>;

const cifras = (trazo: Trazo, decimales: number) => trazo.puntos.map((p) => precio(p.precio, decimales)).join(" → ");

export function BotonDibujar({ dibujos, decimales }: { dibujos: Dibujos; decimales: number }) {
  const [abierto, setAbierto] = useState(false);
  const usar = (tipo: TipoTrazo) => {
    setAbierto(false);
    dibujos.elegirHerramienta(tipo);
  };

  return (
    <DialogTrigger isOpen={abierto} onOpenChange={setAbierto}>
      <Button className="control suelto" aria-label="Dibujar">
        <PencilLine size={16} aria-hidden />
        <span className="texto-dibujar">Dibujar</span>
      </Button>
      <Emergente nombre="Herramientas de dibujo">
        <div className="categorias">
          {CATEGORIAS.map(({ nombre, tipos }) => (
            <section key={nombre} style={{ gridColumn: `span ${tipos.length}` }}>
              <h2 className="seccion-titulo">{nombre}</h2>
              <div className="rejilla" style={{ gridTemplateColumns: `repeat(${tipos.length}, minmax(0, 1fr))` }}>
                {tipos.map((tipo) => {
                  const Icono = ICONOS[tipo];
                  return (
                    <Button
                      key={tipo}
                      className="tarjeta"
                      aria-label={TIPOS_TRAZO[tipo].nombre}
                      isDisabled={dibujos.trazos.length >= TRAZOS_MAXIMOS}
                      onPress={() => usar(tipo)}
                    >
                      <Icono size={22} aria-hidden />
                      {NOMBRES_CORTOS[tipo]}
                    </Button>
                  );
                })}
              </div>
            </section>
          ))}
        </div>
        {dibujos.trazos.length >= TRAZOS_MAXIMOS && (
          <p className="suave">Hay {TRAZOS_MAXIMOS} dibujos, el máximo: borra alguno para poner otro.</p>
        )}
        <section>
          <div className="seccion-cabecera">
            <h2 className="seccion-titulo">Tus dibujos ({dibujos.trazos.length})</h2>
            <span>
              <BotonIcono nombre="Deshacer" isDisabled={!dibujos.hayDeshacer} onPress={() => dibujos.cambiar({ accion: "deshacer" })}>
                <Undo2 size={16} />
              </BotonIcono>
              <BotonIcono nombre="Borrar todos" isDisabled={dibujos.trazos.length === 0} onPress={() => dibujos.cambiar({ accion: "borrarTodos" })}>
                <Trash2 size={16} />
              </BotonIcono>
            </span>
          </div>
          {dibujos.trazos.length === 0 && <p className="suave">Aún no hay ninguno en este mercado. Se guardan en este navegador.</p>}
          <ul className="trazos">
            {dibujos.trazos.map((trazo) => (
              <li key={trazo.id}>
                <Button
                  className="discreto"
                  onPress={() => {
                    setAbierto(false);
                    dibujos.elegirHerramienta(undefined);
                    dibujos.elegir(trazo.id);
                  }}
                >
                  <strong>{TIPOS_TRAZO[trazo.tipo].nombre}</strong> {cifras(trazo, decimales)}
                </Button>
              </li>
            ))}
          </ul>
        </section>
      </Emergente>
    </DialogTrigger>
  );
}

/** Sobre el gráfico: qué hacer con la herramienta elegida, o editar y borrar el dibujo elegido. */
export function BarraDibujo({ dibujos, decimales }: { dibujos: Dibujos; decimales: number }) {
  const { herramienta, elegido } = dibujos;
  if (herramienta) {
    return (
      <div className="barra-dibujo" role="group" aria-label={TIPOS_TRAZO[herramienta].nombre}>
        <p role="status">
          {dibujos.trazos.length >= TRAZOS_MAXIMOS ? `Hay ${TRAZOS_MAXIMOS} dibujos, el máximo: borra alguno.` : TIPOS_TRAZO[herramienta].ayuda}
        </p>
        <Button className="control" onPress={dibujos.ponerSinPuntero}>
          Ponerlo en el último precio
        </Button>
        <BotonIcono nombre="Cancelar" onPress={() => dibujos.elegirHerramienta(undefined)}>
          <X size={18} />
        </BotonIcono>
      </div>
    );
  }
  if (!elegido) return null;
  return (
    <div className="barra-dibujo" role="group" aria-label={`${TIPOS_TRAZO[elegido.tipo].nombre} elegida`}>
      {elegido.puntos.map((punto, i) => (
        <NumberField
          key={`${elegido.id}-${i}`}
          className="campo"
          value={punto.precio}
          minValue={0}
          formatOptions={{ minimumFractionDigits: decimales, maximumFractionDigits: decimales, useGrouping: "always" }}
          onChange={(valor) => {
            if (!(valor > 0)) return;
            const puntos = elegido.puntos.map((p, n) => (n === i ? { ...p, precio: valor } : p));
            dibujos.cambiar({ accion: "cambiar", trazo: { ...elegido, puntos } });
          }}
        >
          <Label>{elegido.puntos.length === 1 ? "Precio" : `Precio ${i + 1}`}</Label>
          <Input autoComplete="off" />
        </NumberField>
      ))}
      <BotonIcono
        nombre="Borrar este dibujo"
        onPress={() => {
          dibujos.cambiar({ accion: "borrar", id: elegido.id });
          dibujos.elegir(undefined);
        }}
      >
        <Trash2 size={18} />
      </BotonIcono>
      <BotonIcono nombre="Deshacer" isDisabled={!dibujos.hayDeshacer} onPress={() => dibujos.cambiar({ accion: "deshacer" })}>
        <Undo2 size={18} />
      </BotonIcono>
      <BotonIcono nombre="Cerrar" onPress={() => dibujos.elegir(undefined)}>
        <X size={18} />
      </BotonIcono>
    </div>
  );
}

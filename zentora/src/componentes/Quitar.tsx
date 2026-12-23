"use client";

// Quitar una operación: el diálogo que pregunta antes y, si se ha desactivado, el aviso para deshacer.
import { Check, Undo2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Button, Checkbox } from "react-aria-components";

const DESHACER_MS = 6000;

export default function ConfirmarQuitar({
  descripcion,
  alCancelar,
  alQuitar,
}: {
  descripcion: string;
  alCancelar: () => void;
  alQuitar: (noPreguntar: boolean) => void;
}) {
  const dialogo = useRef<HTMLDialogElement>(null);
  const cancelar = useRef<HTMLButtonElement>(null);
  const [noPreguntar, setNoPreguntar] = useState(false);

  useEffect(() => {
    dialogo.current!.showModal();
    cancelar.current!.focus(); // Lo seguro, primero.
  }, []);

  // Cerrarlo antes de desmontarlo devuelve el foco a donde estaba.
  const cerrar = (despues: () => void) => () => {
    dialogo.current!.close();
    despues();
  };

  return (
    <dialog
      ref={dialogo}
      className="dialogo"
      aria-labelledby="quitar-titulo"
      aria-describedby="quitar-que"
      // Con Escape: se cierra por el mismo camino, para que el foco vuelva.
      onCancel={(e) => {
        e.preventDefault();
        cerrar(alCancelar)();
      }}
    >
      <h2 id="quitar-titulo">¿Quitar la operación?</h2>
      <p id="quitar-que">{descripcion}</p>
      <Checkbox className="casilla" isSelected={noPreguntar} onChange={setNoPreguntar}>
        <span className="cuadro" aria-hidden>
          <Check size={14} strokeWidth={3} />
        </span>
        No volver a preguntar
      </Checkbox>
      <div className="botones">
        <Button ref={cancelar} className="control" onPress={cerrar(alCancelar)}>
          Cancelar
        </Button>
        <Button className="control peligro" onPress={cerrar(() => alQuitar(noPreguntar))}>
          Quitar
        </Button>
      </div>
    </dialog>
  );
}

/** Se va solo a los pocos segundos; no mientras se señala o se enfoca. */
export function Quitada({ alDeshacer, alCaducar }: { alDeshacer: () => void; alCaducar: () => void }) {
  const [encima, setEncima] = useState(false);
  const [foco, setFoco] = useState(false);

  useEffect(() => {
    if (encima || foco) return;
    const fin = setTimeout(alCaducar, DESHACER_MS);
    return () => clearTimeout(fin);
  }, [encima, foco]);

  return (
    <div
      className="quitada"
      onPointerEnter={() => setEncima(true)}
      onPointerLeave={() => setEncima(false)}
      onFocus={() => setFoco(true)}
      onBlur={() => setFoco(false)}
    >
      Operación quitada
      <Button className="discreto" onPress={alDeshacer}>
        <Undo2 size={16} aria-hidden /> Deshacer
      </Button>
    </div>
  );
}

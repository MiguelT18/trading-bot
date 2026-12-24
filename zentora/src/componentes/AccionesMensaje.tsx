"use client";

// Lo que se puede hacer con un mensaje del chat. Aparece al pasar por encima o al enfocar; en táctil, siempre.
import { Check, Copy, Pencil, Reply, SmilePlus, Trash2 } from "lucide-react";
import { useState } from "react";
import { Button, Menu, MenuItem, MenuTrigger, Popover } from "react-aria-components";

import BotonIcono from "@/componentes/BotonIcono";
import { REACCIONES } from "@/lib/historial";

export default function AccionesMensaje({
  texto,
  reaccion,
  alResponder,
  alReaccionar,
  alEditar,
  alBorrar,
}: {
  texto: string;
  reaccion: string;
  alResponder: () => void;
  alReaccionar?: (reaccion: string) => void; // Sin ella, el mensaje no está guardado y no se puede.
  alEditar?: () => void; // Solo los del trader.
  alBorrar: () => void;
}) {
  const [copiado, setCopiado] = useState(false);
  const [preguntando, setPreguntando] = useState(false);

  async function copiar() {
    await navigator.clipboard.writeText(texto);
    setCopiado(true);
    setTimeout(() => setCopiado(false), 1500);
  }

  if (preguntando)
    return (
      <div className="acciones-mensaje" data-abierto role="alertdialog" aria-label="Eliminar mensaje">
        <span>¿Eliminar la pregunta y su respuesta?</span>
        <Button className="discreto peligro" autoFocus onPress={alBorrar}>
          Eliminar
        </Button>
        <Button className="discreto" onPress={() => setPreguntando(false)}>
          Cancelar
        </Button>
      </div>
    );

  return (
    <div className="acciones-mensaje" role="toolbar" aria-label="Acciones del mensaje">
      {reaccion && alReaccionar && (
        <Button className="reaccion" aria-label={`Quitar la reacción ${reaccion}`} onPress={() => alReaccionar("")}>
          {reaccion}
        </Button>
      )}
      <BotonIcono nombre={copiado ? "Copiado" : "Copiar"} onPress={() => void copiar()}>
        {copiado ? <Check size={16} /> : <Copy size={16} />}
      </BotonIcono>
      <BotonIcono nombre="Responder" onPress={alResponder}>
        <Reply size={16} />
      </BotonIcono>
      {alReaccionar && (
        <MenuTrigger>
          <Button className="icono" aria-label="Reaccionar">
            <SmilePlus size={16} />
          </Button>
          <Popover className="menu-reacciones">
            <Menu aria-label="Reacciones" onAction={(clave) => alReaccionar(String(clave))}>
              {REACCIONES.map((r) => (
                <MenuItem key={r} id={r} textValue={r}>
                  {r}
                </MenuItem>
              ))}
            </Menu>
          </Popover>
        </MenuTrigger>
      )}
      {alEditar && (
        <BotonIcono nombre="Editar" onPress={alEditar}>
          <Pencil size={16} />
        </BotonIcono>
      )}
      <BotonIcono nombre="Eliminar" onPress={() => setPreguntando(true)}>
        <Trash2 size={16} />
      </BotonIcono>
    </div>
  );
}

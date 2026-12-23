"use client";

// Apuntar en el registro la operación colocada, con el motivo (E12.1).
import { BookmarkPlus } from "lucide-react";
import { useEffect, useState } from "react";
import { Button } from "react-aria-components";

import type { Operacion, Seleccion } from "@/lib/api";
import { enviar, paraGuardar } from "@/lib/cuenta";

export default function Apuntar({ operacion, seleccion }: { operacion: Operacion; seleccion: Seleccion }) {
  const [motivo, setMotivo] = useState("");
  const [estado, setEstado] = useState<{ tipo: "guardando" | "guardada" | "error"; texto?: string }>();

  // Si cambia la operación, es otra: se puede volver a apuntar.
  useEffect(() => setEstado(undefined), [operacion, seleccion]);

  async function apuntar() {
    setEstado({ tipo: "guardando" });
    try {
      await enviar("/api/operaciones", paraGuardar(operacion, seleccion.mercado, seleccion.temporalidad, motivo));
      setEstado({ tipo: "guardada" });
    } catch (error) {
      setEstado({ tipo: "error", texto: (error as Error).message });
    }
  }

  return (
    <div className="apuntar">
      <label className="campo">
        <span>Motivo (opcional)</span>
        <textarea rows={2} maxLength={500} value={motivo} onChange={(e) => setMotivo(e.target.value)} placeholder="Qué viste para tomarla" />
      </label>
      <Button className="control" onPress={apuntar} isDisabled={estado?.tipo === "guardando" || estado?.tipo === "guardada"}>
        <BookmarkPlus size={18} aria-hidden />
        {estado?.tipo === "guardada" ? "Apuntada" : "Apuntar en mi registro"}
      </Button>
      <p className={estado?.tipo === "error" ? "error" : "suave"} role="status">
        {estado?.tipo === "error"
          ? estado.texto
          : estado?.tipo === "guardada"
            ? "Cuando la cierres, anota el precio de salida en «Mi perfil»."
            : "Apuntar no abre ninguna operación en tu bróker."}
      </p>
    </div>
  );
}

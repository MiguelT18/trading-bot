"use client";

// Todas las conversaciones guardadas, de la más reciente a la más antigua, como en otros asistentes.
import { Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { Button } from "react-aria-components";

import BotonIcono from "@/componentes/BotonIcono";
import { pedir } from "@/lib/api";
import { cambiarHistorial, limpiarHistorial, type Conversacion } from "@/lib/historial";

const fecha = new Intl.DateTimeFormat("es-ES", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

export default function Historial({
  alAbrir,
  alBorrar,
}: {
  alAbrir: (conversacion: Conversacion) => void;
  alBorrar: (conversacion: Conversacion) => void; // Ya borrada: para quitarla de la pantalla si está abierta.
}) {
  const [lista, setLista] = useState<Conversacion[]>();
  const [error, setError] = useState("");
  const [porBorrar, setPorBorrar] = useState("");

  useEffect(() => {
    pedir<unknown>("/api/chats")
      .then((datos) => setLista(limpiarHistorial(datos)))
      .catch((fallo: Error) => setError(fallo.message));
  }, []);

  async function borrar(conversacion: Conversacion) {
    try {
      await cambiarHistorial("borrar", { ids: conversacion.turnos.map((t) => t.id) });
      setLista((antes) => antes?.filter((c) => c.id !== conversacion.id));
      alBorrar(conversacion);
    } catch (fallo) {
      setError((fallo as Error).message);
    }
    setPorBorrar("");
  }

  return (
    <div className="historial">
      <h3>Tus conversaciones</h3>
      {error && <p role="alert">{error}</p>}
      {!lista && !error && <p className="suave">Cargando…</p>}
      {lista?.length === 0 && <p className="suave">Todavía no hay ninguna. Lo que preguntes a Nexa queda aquí.</p>}
      <ul>
        {lista?.map((c) => (
          <li key={c.id}>
            <Button className="abrir" onPress={() => alAbrir(c)}>
              <strong>{c.titulo}</strong>
              <span>
                {c.mercado} · {c.momento ? fecha.format(new Date(c.momento)) : ""} · {c.turnos.length}{" "}
                {c.turnos.length === 1 ? "pregunta" : "preguntas"}
              </span>
            </Button>
            {porBorrar === c.id ? (
              <Button className="discreto peligro" autoFocus onPress={() => void borrar(c)} onBlur={() => setPorBorrar("")}>
                Eliminar
              </Button>
            ) : (
              <BotonIcono nombre="Eliminar la conversación" onPress={() => setPorBorrar(c.id)}>
                <Trash2 size={16} />
              </BotonIcono>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}

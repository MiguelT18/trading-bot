"use client";

// Todas las conversaciones guardadas, de la más reciente a la más antigua, como en otros asistentes.
import { Trash2, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Button } from "react-aria-components";

import { useCuenta } from "@/componentes/Acceso";
import BotonIcono from "@/componentes/BotonIcono";
import { pedir } from "@/lib/api";
import { guardarCharla, leerCharla } from "@/lib/conversaciones";
import { cambiarHistorial, limpiarHistorial, type Conversacion } from "@/lib/historial";

const TANDA = 12; // Conversaciones que se pintan cada vez.

const fecha = new Intl.DateTimeFormat("es-ES", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

export default function Historial({
  alAbrir,
  alBorrar,
}: {
  alAbrir: (conversacion: Conversacion) => void;
  alBorrar: (conversacion: Conversacion) => void; // Ya borrada: para quitarla de la pantalla si está abierta.
}) {
  const usuario = useCuenta()?.usuario.usuario;
  const clave = usuario ? `historial:${usuario}` : "";
  // Lo último visto se enseña al instante mientras llega lo nuevo; al cerrar la sesión se olvida.
  const [lista, setLista] = useState<Conversacion[] | undefined>(() => leerCharla<Conversacion[]>(clave));
  const [visibles, setVisibles] = useState(TANDA);
  const final = useRef<HTMLDivElement>(null);
  const [error, setError] = useState("");
  const [porBorrar, setPorBorrar] = useState("");

  useEffect(() => {
    pedir<unknown>("/api/chats")
      .then((datos) => setLista(limpiarHistorial(datos)))
      .catch((fallo: Error) => setError(fallo.message));
  }, []);

  useEffect(() => {
    if (lista) guardarCharla(clave, lista);
  }, [clave, lista]);

  // Al acercarse al final se pinta la siguiente tanda.
  const quedan = (lista?.length ?? 0) - visibles;
  useEffect(() => {
    if (quedan <= 0 || !final.current) return;
    const vigia = new IntersectionObserver(([entrada]) => entrada.isIntersecting && setVisibles((n) => n + TANDA), {
      rootMargin: "200px",
    });
    vigia.observe(final.current);
    return () => vigia.disconnect();
  }, [quedan]);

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
    <div className="historial" aria-busy={!lista && !error}>
      <h3>Tus conversaciones</h3>
      {error && <p role="alert">{error}</p>}
      {!lista && !error && (
        <>
          <p className="solo-lector" role="status">
            Cargando conversaciones
          </p>
          <ul aria-hidden>
            {[78, 56, 68, 44].map((ancho, i) => (
              <li key={ancho} className="hueco-conversacion" style={{ animationDelay: `${i * 90}ms` }}>
                <i style={{ width: `${ancho}%` }} />
                <i />
              </li>
            ))}
          </ul>
        </>
      )}
      {lista?.length === 0 && <p className="suave">Todavía no hay ninguna. Lo que preguntes a Nexa queda aquí.</p>}
      <ul>
        {lista?.slice(0, visibles).map((c, i) => (
          <li key={c.id} className="entra" style={{ animationDelay: `${(i % TANDA) * 45}ms` }}>
            <Button className="abrir" onPress={() => alAbrir(c)}>
              <strong>{c.titulo}</strong>
              <span>
                {c.mercado} · {c.momento ? fecha.format(new Date(c.momento)) : ""} · {c.turnos.length}{" "}
                {c.turnos.length === 1 ? "pregunta" : "preguntas"}
              </span>
            </Button>
            {porBorrar === c.id ? (
              // «No borrar» queda donde estaba la papelera: un doble toque no borra.
              <span className="confirmar-borrado" onBlur={(e) => !e.currentTarget.contains(e.relatedTarget) && setPorBorrar("")}>
                <Button className="discreto peligro" onPress={() => void borrar(c)}>
                  Eliminar
                </Button>
                <BotonIcono nombre="No borrar" autoFocus onPress={() => setPorBorrar("")}>
                  <X size={16} />
                </BotonIcono>
              </span>
            ) : (
              <BotonIcono nombre="Eliminar la conversación" onPress={() => setPorBorrar(c.id)}>
                <Trash2 size={16} />
              </BotonIcono>
            )}
          </li>
        ))}
      </ul>
      {quedan > 0 && <div ref={final} />}
    </div>
  );
}

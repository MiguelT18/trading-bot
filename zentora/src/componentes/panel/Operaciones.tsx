"use client";

// La lista de operaciones apuntadas: anotar su salida, borrarlas o borrar todo lo guardado.
import { useState, type FormEvent } from "react";
import { Button } from "react-aria-components";

import { Seccion } from "@/componentes/panel/Cifra";
import { resultado, type Guardada } from "@/lib/cuenta";

const A_LA_VISTA = 8;

type Propias = { operaciones: Guardada[]; alMandar: (ruta: string, cuerpo: unknown) => Promise<void>; className?: string };

export default function Operaciones({ operaciones, alMandar, className }: Propias) {
  const [seguro, setSeguro] = useState(""); // Lo que se va a borrar, pendiente de confirmar.
  const [todas, setTodas] = useState(false);
  // Las abiertas salen siempre: son las que esperan su salida.
  const vistas = todas ? operaciones : operaciones.filter((o, i) => i < A_LA_VISTA || o.resultado_r === null);

  const mandar = (ruta: string, cuerpo: unknown) => {
    setSeguro("");
    void alMandar(ruta, cuerpo);
  };

  const cerrar = (id: string) => (evento: FormEvent<HTMLFormElement>) => {
    evento.preventDefault();
    const salida = Number(String(new FormData(evento.currentTarget).get("salida")).replace(",", "."));
    mandar("/api/operaciones/cerrar", { id, salida });
  };

  return (
    <Seccion titulo="Tus operaciones" className={className}>
      <div className="perfil">
        {operaciones.length === 0 && <p className="suave">Coloca una operación y pulsa «Apuntar en mi registro».</p>}
        <ul>
          {vistas.map((o) => (
            <li key={o.id}>
              <p>
                <strong>
                  {o.direccion === "compra" ? "Compra" : "Venta"} {o.mercado} · {o.temporalidad}
                </strong>
                {o.resultado_r !== null && <span className={o.resultado_r > 0 ? "text-sube" : o.resultado_r < 0 ? "text-baja" : ""}>{resultado(o.resultado_r)}</span>}
              </p>
              <p className="suave">
                {new Date(o.creada).toLocaleDateString("es-ES")} · Entrada {o.entrada} · Stop {o.stop}
                {o.objetivo !== null && ` · Objetivo ${o.objetivo}`}
                {o.salida !== null && ` · Salida ${o.salida}`}
              </p>
              {o.motivo && <p className="suave">{o.motivo}</p>}
              {o.resultado_r === null && (
                <form onSubmit={cerrar(o.id)}>
                  <input name="salida" inputMode="decimal" pattern="[0-9]+([.,][0-9]+)?" required aria-label={`Precio de salida de ${o.mercado}`} placeholder="Precio de salida" autoComplete="off" />
                  <button type="submit" className="control">
                    Cerrar
                  </button>
                </form>
              )}
              <Button className="discreto" onPress={() => (seguro === o.id ? mandar("/api/operaciones/borrar", { id: o.id }) : setSeguro(o.id))}>
                {seguro === o.id ? "¿Seguro? Pulsa otra vez para borrarla" : "Borrar"}
              </Button>
            </li>
          ))}
        </ul>
        {operaciones.length > A_LA_VISTA && (
          <Button className="discreto" onPress={() => setTodas(!todas)}>
            {todas ? "Ver menos" : `Ver las ${operaciones.length} operaciones`}
          </Button>
        )}
        <Button className="discreto" onPress={() => (seguro === "todo" ? mandar("/api/registro/borrar", { confirmar: true }) : setSeguro("todo"))}>
          {seguro === "todo" ? "¿Seguro? Se borran chats y operaciones, sin vuelta atrás" : "Borrar todo lo guardado"}
        </Button>
      </div>
    </Seccion>
  );
}

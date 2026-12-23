"use client";

// El perfil del trader: lo que cuentan sus operaciones apuntadas, y la lista para cerrarlas o borrarlas.
import { LogOut } from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Button } from "react-aria-components";

import { useCuenta } from "@/componentes/Acceso";
import { pedir } from "@/lib/api";
import { enviar, resultado, SESION_TERMINADA, type Guardada, type Perfil as Resumen } from "@/lib/cuenta";
import { usd } from "@/lib/formato";

const lista = (pares: [string, number][]) => pares.map(([nombre, veces]) => `${nombre} (${veces})`).join(", ") || "—";
const dato = (valor: number | null, texto: (v: number) => string) => (valor === null ? "—" : texto(valor));

export default function Perfil({ visible }: { visible: boolean }) {
  const cuenta = useCuenta();
  const [resumen, setResumen] = useState<Resumen>();
  const [operaciones, setOperaciones] = useState<Guardada[]>([]);
  const [error, setError] = useState("");
  const [seguro, setSeguro] = useState(""); // Lo que se va a borrar, pendiente de confirmar.

  const cargar = useCallback(async () => {
    try {
      const [nuevo, guardadas] = await Promise.all([
        pedir<Resumen>("/api/perfil"),
        pedir<{ operaciones: Guardada[] }>("/api/operaciones"),
      ]);
      setResumen(nuevo);
      setOperaciones(guardadas.operaciones);
      setError("");
    } catch (fallo) {
      setError((fallo as Error).message);
      dispatchEvent(new Event(SESION_TERMINADA)); // Si fue la sesión, se vuelve a la entrada.
    }
  }, []);

  useEffect(() => {
    setSeguro("");
    if (visible) void cargar();
  }, [visible, cargar]);

  if (!cuenta) return null;

  async function mandar(ruta: string, cuerpo: unknown) {
    setSeguro("");
    try {
      await enviar(ruta, cuerpo);
      await cargar();
    } catch (fallo) {
      setError((fallo as Error).message);
    }
  }

  const cerrar = (id: string) => (evento: FormEvent<HTMLFormElement>) => {
    evento.preventDefault();
    const salida = Number(String(new FormData(evento.currentTarget).get("salida")).replace(",", "."));
    void mandar("/api/operaciones/cerrar", { id, salida });
  };

  return (
    <div className="perfil">
      <div className="titulo">
        <h2>{cuenta.usuario.nombre}</h2>
        <Button className="discreto" onPress={cuenta.salir}>
          <LogOut size={16} aria-hidden /> Salir
        </Button>
      </div>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {!resumen ? (
        !error && <p className="suave">Cargando tu perfil…</p>
      ) : (
        <>
          {resumen.aviso && <p className="suave">{resumen.aviso}</p>}
          <dl>
            {(
              [
                ["Operaciones apuntadas", `${resumen.operaciones} (${resumen.abiertas} abiertas)`],
                ["Terminaron en ganancia", dato(resumen.aciertos_pct, (v) => `${v} %`)],
                ["Resultado medio", dato(resumen.r_media, resultado)],
                ["Resultado total", dato(resumen.r_total, resultado)],
                ["Compras / ventas", `${resumen.compras} / ${resumen.ventas}`],
                ["Objetivo por cada 1 arriesgado", dato(resumen.relacion_mediana, (v) => v.toLocaleString("es-ES"))],
                ["Pérdida prevista habitual", dato(resumen.perdida_mediana_usd, usd)],
                ["Con motivo escrito", dato(resumen.con_motivo_pct, (v) => `${v} %`)],
                ["Mercados que operas", lista(resumen.mercados)],
                ["Temporalidades", lista(resumen.temporalidades)],
                ["Preguntas a Nexa", `${resumen.preguntas}`],
                ["Sobre qué preguntas", lista(resumen.preguntas_mercados)],
              ] as const
            ).map(([nombre, valor]) => (
              <div key={nombre}>
                <dt>{nombre}</dt>
                <dd>{valor}</dd>
              </div>
            ))}
          </dl>
          <p className="suave">
            R es las veces que ganaste o perdiste lo que arriesgabas, antes de spread, swap y comisiones. El perfil
            describe lo que hiciste; no predice ni recomienda.
          </p>

          <h3>Tus operaciones</h3>
          {operaciones.length === 0 && <p className="suave">Coloca una operación y pulsa «Apuntar en mi registro».</p>}
          <ul>
            {operaciones.map((o) => (
              <li key={o.id}>
                <p>
                  <strong>
                    {o.direccion === "compra" ? "Compra" : "Venta"} {o.mercado} · {o.temporalidad}
                  </strong>
                  {o.resultado_r !== null && <span>{resultado(o.resultado_r)}</span>}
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
                <Button
                  className="discreto"
                  onPress={() => (seguro === o.id ? void mandar("/api/operaciones/borrar", { id: o.id }) : setSeguro(o.id))}
                >
                  {seguro === o.id ? "¿Seguro? Pulsa otra vez para borrarla" : "Borrar"}
                </Button>
              </li>
            ))}
          </ul>
          <Button
            className="discreto"
            onPress={() => (seguro === "todo" ? void mandar("/api/registro/borrar", { confirmar: true }) : setSeguro("todo"))}
          >
            {seguro === "todo" ? "¿Seguro? Se borran chats y operaciones, sin vuelta atrás" : "Borrar todo lo guardado"}
          </Button>
        </>
      )}
    </div>
  );
}

"use client";

import { useEffect, useState } from "react";

import { pedir, type Ficha, type Operacion } from "@/lib/api";

const CAMPOS = [
  ["entrada", "Entrada"],
  ["stop", "Stop"],
  ["objetivo", "Objetivo (opcional)"],
  ["lote", "Lote"],
  ["saldo", "Saldo actual en USD (para los límites)"],
  ["riesgo", "Riesgo % del saldo (0,5 si se deja vacío; máximo 1)"],
] as const;

type Props = {
  mercado: string;
  operacion: Operacion | undefined;
  alCambiar: (operacion: Operacion | undefined) => void;
  alColocar: () => void;
};

const usd = (valor: number) => `${valor.toFixed(2)} USD`;

export default function FichaRiesgo({ mercado, operacion, alCambiar, alColocar }: Props) {
  const [ficha, setFicha] = useState<Ficha>();
  const [error, setError] = useState("");

  useEffect(() => {
    setFicha(undefined);
    setError("");
    if (!operacion?.entrada || !operacion.stop) return;
    const control = new AbortController();
    // Pequeña espera: al arrastrar una línea no se pide un cálculo por cada píxel.
    const espera = setTimeout(async () => {
      const consulta = new URLSearchParams({ mercado, ...operacion });
      try {
        setFicha(await pedir<Ficha>(`/api/ficha?${consulta}`, control.signal));
      } catch (fallo) {
        if (!control.signal.aborted) setError((fallo as Error).message);
      }
    }, 200);
    return () => {
      control.abort();
      clearTimeout(espera);
    };
  }, [mercado, operacion]);

  if (!operacion) {
    return (
      <aside aria-label="Mi operación">
        <h2>Mi operación</h2>
        <p>Coloca tu entrada, stop y objetivo, y arrastra las líneas sobre el gráfico.</p>
        <button type="button" onClick={alColocar}>
          Colocar operación
        </button>
      </aside>
    );
  }

  return (
    <aside aria-label="Mi operación">
      <h2>Mi operación</h2>
      <form onSubmit={(evento) => evento.preventDefault()}>
        {CAMPOS.map(([campo, etiqueta]) => (
          <label key={campo}>
            {etiqueta}
            <input
              type="number"
              inputMode="decimal"
              step="any"
              min="0"
              required={campo === "entrada" || campo === "stop"}
              value={operacion[campo]}
              onChange={(e) => alCambiar({ ...operacion, [campo]: e.target.value })}
            />
          </label>
        ))}
      </form>
      <button type="button" onClick={() => alCambiar(undefined)}>
        Quitar
      </button>

      <div aria-live="polite">
        {error && <p className="error">{error}</p>}
        {ficha && (
          <>
            <h3>
              {ficha.direccion === "compra" ? "Compra" : "Venta"} de {ficha.lote} lotes
            </h3>
            <dl>
              <dt>Si salta el stop pierdes</dt>
              <dd>{usd(ficha.perdida)}</dd>
              {ficha.ganancia !== null && (
                <>
                  <dt>Si llega al objetivo ganas</dt>
                  <dd>
                    {usd(ficha.ganancia)} ({ficha.relacion} por cada 1)
                  </dd>
                </>
              )}
              <dt>Spread mínimo (ya incluido)</dt>
              <dd>{usd(ficha.spread)}</dd>
              <dt>Swap por cada noche</dt>
              <dd>{ficha.swap_noche < 0 ? `cobras ${usd(-ficha.swap_noche)}` : `pagas ${usd(ficha.swap_noche)}`}</dd>
              {ficha.riesgo_usd !== null && (
                <>
                  <dt>Lote para arriesgar como mucho {usd(ficha.riesgo_usd)}</dt>
                  <dd>{ficha.lote_por_riesgo ?? `ni el mínimo (${ficha.lote_minimo}) cabe`}</dd>
                </>
              )}
              {ficha.limite !== null && (
                <>
                  <dt>Lote máximo sin pasar de {usd(ficha.limite)}</dt>
                  <dd>{ficha.lote_maximo_permitido ?? `ni el mínimo (${ficha.lote_minimo}) cabe`}</dd>
                </>
              )}
            </dl>
            <ul>
              {ficha.avisos.map((aviso) => (
                <li key={aviso}>{aviso}</li>
              ))}
            </ul>
          </>
        )}
      </div>
    </aside>
  );
}

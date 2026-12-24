"use client";

// La ficha de la operación: cuánto se pierde y se gana, sus costes y los campos para escribirla.
import { useState } from "react";
import { Button, Input, Label, NumberField } from "react-aria-components";

import Ayuda from "@/componentes/Ayuda";
import { Ganas, Pierdes } from "@/componentes/Cifras";
import type { Operacion } from "@/lib/api";
import type { EstadoFicha } from "@/lib/ficha";
import { ayudaRelacion, ayudaSpread, ayudaSwap, precio, usd } from "@/lib/formato";

type Props = {
  operacion: Operacion | undefined;
  estado: EstadoFicha;
  decimales: number;
  alCambiar: (operacion: Operacion | undefined) => void;
  alColocar: () => void;
  puedeColocar: boolean; // Falso hasta que el precio está confirmado.
  alQuitar: () => void;
  recienQuitada: boolean; // Para no dejar el foco perdido al desaparecer «Quitar».
};

export default function FichaRiesgo({
  operacion,
  estado,
  decimales,
  alCambiar,
  alColocar,
  puedeColocar,
  alQuitar,
  recienQuitada,
}: Props) {
  const { ficha, error, alDia } = estado;
  // Con qué stop y objetivo se colocó: mientras no cambien, se pide ajustarlos.
  const niveles = operacion && `${operacion.stop}|${operacion.objetivo}`;
  const [partida, setPartida] = useState(niveles);
  if (operacion ? partida === undefined : partida !== undefined) setPartida(niveles);
  const ajustada = niveles !== partida;

  if (!operacion) {
    return (
      <div className="vacio">
        <h2>Mi operación</h2>
        <p>Calcula cuánto puedes ganar o perder antes de entrar. Zentora no abre nada en tu bróker.</p>
        <ol className="pasos">
          <li>Pulsa el botón: aparecen en el gráfico las líneas de Entrada, Stop y Objetivo.</li>
          <li>
            {/* En un solo span: cada paso es una rejilla y las negritas sueltas se repartirían en celdas. */}
            <span>
              Arrastra el <strong>Stop</strong> (stop-loss) y el <strong>Objetivo</strong> (take-profit) a tus precios.
            </span>
          </li>
          <li>Mira el resultado y, si te convence, ábrela tú en tu bróker.</li>
        </ol>
        <Button
          className="control principal colocar-abajo"
          autoFocus={recienQuitada}
          onPress={alColocar}
          isDisabled={!puedeColocar}
        >
          Preparar operación
        </Button>
      </div>
    );
  }

  const campo = (clave: keyof Operacion, etiqueta: string, minimo: number, maximo: number, ayuda?: string) => (
    <NumberField
      className={`campo nivel-${clave}`}
      name={clave}
      value={operacion[clave] === "" ? NaN : Number(operacion[clave])}
      onChange={(valor) => alCambiar({ ...operacion, [clave]: Number.isNaN(valor) ? "" : String(valor) })}
      minValue={0}
      formatOptions={{ minimumFractionDigits: minimo, maximumFractionDigits: maximo, useGrouping: "always" }}
    >
      <Label>{etiqueta}</Label>
      <Input placeholder={ayuda} autoComplete="off" />
    </NumberField>
  );

  return (
    <div className="ficha">
      <div className="titulo">
        <h2>
          {ficha ? `${ficha.direccion === "compra" ? "Compra" : "Venta"} de ${precio(ficha.lote, 2)} lotes` : "Mi operación"}
        </h2>
        <Button className="discreto" onPress={alQuitar}>
          Quitar
        </Button>
      </div>

      <div className={ajustada ? "guia hecha" : "guia"} role="status">
        {ajustada ? (
          <p>Niveles ajustados. Zentora no abre nada: la operación la abres tú en tu bróker.</p>
        ) : (
          <>
            <p>
              <strong>Ahora ajusta tu Stop y tu Objetivo.</strong>
            </p>
            <p>Arrastra sus líneas en el gráfico o escribe los precios abajo. Los de ahora son solo un punto de partida.</p>
          </>
        )}
      </div>

      <div aria-live="polite" aria-busy={!alDia} className="resultado">
        {error && <p className="error">{error}</p>}
        {!ficha && !error && <p className="suave">Calculando el riesgo…</p>}
        {ficha && (
          <>
            <div className="par">
              <Pierdes ficha={ficha} etiqueta="Si salta el stop pierdes" />
              <Ganas ficha={ficha} etiqueta="Si llega al objetivo ganas" />
            </div>
            <dl>
              {ficha.relacion !== null && (
                <div>
                  <dt>
                    Ganancia por cada 1 arriesgado
                    <Ayuda nombre="Qué es la ganancia por cada 1 arriesgado">{ayudaRelacion(ficha)}</Ayuda>
                  </dt>
                  <dd>{precio(ficha.relacion, 2)}</dd>
                </div>
              )}
              <div>
                <dt>
                  Spread mínimo (ya incluido)
                  <Ayuda nombre="Qué es el spread">{ayudaSpread(ficha)}</Ayuda>
                </dt>
                <dd>{usd(ficha.spread)}</dd>
              </div>
              <div>
                <dt>
                  Swap por cada noche
                  <Ayuda nombre="Qué es el swap">{ayudaSwap(ficha)}</Ayuda>
                </dt>
                <dd>{ficha.swap_noche < 0 ? `cobras ${usd(-ficha.swap_noche)}` : `pagas ${usd(ficha.swap_noche)}`}</dd>
              </div>
              {ficha.riesgo_usd !== null && (
                <div>
                  <dt>Lote para arriesgar como mucho {usd(ficha.riesgo_usd)}</dt>
                  <dd>{ficha.lote_por_riesgo ?? `ni el mínimo (${ficha.lote_minimo}) cabe`}</dd>
                </div>
              )}
              {ficha.limite !== null && (
                <div>
                  <dt>Lote máximo sin pasar de {usd(ficha.limite)}</dt>
                  <dd>{ficha.lote_maximo_permitido ?? `ni el mínimo (${ficha.lote_minimo}) cabe`}</dd>
                </div>
              )}
            </dl>
            <ul className="avisos">
              {ficha.avisos.map((aviso) => (
                <li key={aviso}>{aviso}</li>
              ))}
            </ul>
          </>
        )}
      </div>

      <form className="campos" onSubmit={(evento) => evento.preventDefault()}>
        {campo("entrada", "Entrada", decimales, decimales)}
        {campo("stop", "Stop (stop-loss)", decimales, decimales)}
        {campo("objetivo", "Objetivo (opcional)", decimales, decimales)}
        {campo("lote", "Lote", 2, 3)}
        {campo("saldo", "Saldo en USD", 2, 2, "Para los límites")}
        {campo("riesgo", "Riesgo % (máx. 1)", 0, 2, "0,5")}
      </form>
    </div>
  );
}

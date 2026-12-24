"use client";

// La ficha de la operación: cuánto se pierde y se gana, sus costes y los campos para escribirla.
import { CircleCheck, ExternalLink, MousePointerClick, MoveVertical } from "lucide-react";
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
        <p>Mira cuánto ganas o pierdes antes de entrar.</p>
        <ol className="pasos">
          <li>
            <MousePointerClick size={20} aria-hidden />
            <span>Pulsa «Preparar»</span>
          </li>
          <li className="clave">
            <MoveVertical size={20} aria-hidden />
            <span>
              Ajusta tu <b className="ficha-nivel stop">Stop</b> y tu <b className="ficha-nivel objetivo">Objetivo</b>
            </span>
          </li>
          <li>
            <ExternalLink size={20} aria-hidden />
            <span>Ábrela tú en tu bróker</span>
          </li>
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

      <section className={ajustada ? "guia hecha" : "guia"} aria-labelledby="titulo-guia">
        <h3 id="titulo-guia" role="status">
          {ajustada ? <CircleCheck size={20} aria-hidden /> : <MoveVertical size={20} aria-hidden />}
          {ajustada ? "Niveles ajustados" : "Ajusta tu Stop y tu Objetivo"}
        </h3>
        <div className="campos">
          {campo("stop", "Stop", decimales, decimales)}
          {campo("objetivo", "Objetivo", decimales, decimales, "Opcional")}
        </div>
        <p>{ajustada ? "Ábrela tú en tu bróker." : "Arrastra sus líneas o escribe el precio."}</p>
      </section>

      <div aria-live="polite" aria-busy={!alDia} className="resultado">
        {error && <p className="error">{error}</p>}
        {!ficha && !error && <p className="suave">Calculando el riesgo…</p>}
        {ficha && (
          <>
            <div className="par">
              <Pierdes ficha={ficha} />
              <Ganas ficha={ficha} />
            </div>
            <dl>
              {ficha.relacion !== null && (
                <div>
                  <dt>
                    Por cada 1 arriesgado
                    <Ayuda nombre="Qué es la ganancia por cada 1 arriesgado">{ayudaRelacion(ficha)}</Ayuda>
                  </dt>
                  <dd>{precio(ficha.relacion, 2)}</dd>
                </div>
              )}
              <div>
                <dt>
                  Spread (incluido)
                  <Ayuda nombre="Qué es el spread">{ayudaSpread(ficha)}</Ayuda>
                </dt>
                <dd>{usd(ficha.spread)}</dd>
              </div>
              <div>
                <dt>
                  Swap por noche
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
        {campo("lote", "Lote", 2, 3)}
        {campo("saldo", "Saldo en USD", 2, 2, "Para los límites")}
        {campo("riesgo", "Riesgo % (máx. 1)", 0, 2, "0,5")}
      </form>
    </div>
  );
}

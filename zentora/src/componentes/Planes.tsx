"use client";

// Al acabar la explicación de Nexa: primero se elige cuánto riesgo y solo entonces salen los planes.
import { ChartCandlestick } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Button, ToggleButton, ToggleButtonGroup } from "react-aria-components";

import { precio } from "@/lib/formato";
import { esPerfil, PERFILES, type Plan, type Riesgo } from "@/lib/planes";

export default function Planes({
  planes,
  decimales,
  oculto,
  alPoner,
}: {
  planes: Plan[];
  oculto: boolean; // Sigue montado para no olvidar lo elegido al volver a un paso anterior.
  decimales: number;
  alPoner: (plan: Plan) => void;
}) {
  const [perfil, setPerfil] = useState<Riesgo | null>(null); // Sin preselección: elige el trader.
  const vistos = planes.filter((p) => p.perfil === perfil);
  const seccion = useRef<HTMLElement>(null);
  useEffect(() => {
    if (perfil && !oculto) seccion.current?.scrollIntoView({ block: "nearest" });
  }, [perfil, oculto]);
  return (
    <section ref={seccion} className="planes" aria-label="Planes de entrada" hidden={oculto}>
      <h3 className="pregunta-riesgo">¿Qué riesgo quieres asumir?</h3>
      <ToggleButtonGroup
        className="riesgos"
        aria-label="Cuánto riesgo quieres asumir"
        selectionMode="single"
        selectedKeys={perfil ? [perfil] : []}
        onSelectionChange={(claves) => {
          const [clave] = claves;
          setPerfil(esPerfil(clave) ? clave : null);
        }}
      >
        {PERFILES.map((p) => (
          <ToggleButton key={p.valor} id={p.valor} className="riesgo">
            <strong>{p.texto}</strong>
            <span>{p.cuando}</span>
          </ToggleButton>
        ))}
      </ToggleButtonGroup>

      {perfil && vistos.length === 0 && <p className="suave">Con este riesgo no hay ahora ningún plan que compense.</p>}
      {vistos.map((plan) => (
        <article key={plan.direccion} className="plan">
          <h3>
            {plan.direccion === "compra" ? "Compra" : "Venta"}
            <span className="suave">
              {plan.tendencia === "sin tendencia clara" ? "sin tendencia clara" : `${plan.tendencia} de la tendencia`}
            </span>
          </h3>
          <p>{plan.espera}</p>
          <dl>
            {(["entrada", "stop", "objetivo"] as const).map((campo) => (
              <div key={campo}>
                <dt>{campo}</dt>
                <dd>{precio(plan[campo], decimales)}</dd>
              </div>
            ))}
          </dl>
          <p className="suave">
            Ganas {plan.relacion.toLocaleString("es-ES")} por cada 1 que arriesgas. Para no perder tendrías que acertar
            más del {plan.acierto_minimo_pct} %. Arriesga como mucho el {plan.riesgo_pct.toLocaleString("es-ES")} % de tu
            saldo.
          </p>
          <p className="suave">{plan.anula}</p>
          <Button className="control principal" onPress={() => alPoner(plan)}>
            <ChartCandlestick size={16} aria-hidden /> Poner en el gráfico
          </Button>
        </article>
      ))}
      {perfil && (
        <p className="suave nota-planes">
          Salen de las zonas del gráfico. No está comprobado que ganen: decides tú y apuntar no abre nada en tu bróker.
        </p>
      )}
    </section>
  );
}

"use client";

// Los planes de entrada al acabar la explicación de Nexa, con el riesgo elegido en «Ajustes».
import { ChartCandlestick } from "lucide-react";
import { Button } from "react-aria-components";

import { precio } from "@/lib/formato";
import { PERFILES, type Plan } from "@/lib/planes";

export default function Planes({
  planes,
  decimales,
  oculto,
  alPoner,
}: {
  planes: Plan[];
  decimales: number;
  oculto: boolean; // Salen al acabar la explicación.
  alPoner: (plan: Plan) => void;
}) {
  const nivel = PERFILES.find((p) => p.valor === planes[0]?.perfil);
  return (
    <section className="planes" aria-label="Planes de entrada" hidden={oculto}>
      <h3 className="pregunta-riesgo">Tus planes con riesgo {nivel?.texto.toLowerCase()}</h3>
      <p className="suave nota-planes">El riesgo se cambia en «Ajustes».</p>
      {planes.map((plan) => (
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
      <p className="suave nota-planes">
        Salen de las zonas del gráfico. No está comprobado que ganen: decides tú y apuntar no abre nada en tu bróker.
      </p>
    </section>
  );
}

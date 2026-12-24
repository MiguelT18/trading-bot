"use client";

// Las alternativas de entrada bajo la respuesta de Nexa: se elige cuánto riesgo y se ponen en el gráfico.
import { ChartCandlestick } from "lucide-react";
import { Button, ToggleButton, ToggleButtonGroup } from "react-aria-components";

import { useGuardado } from "@/lib/guardado";
import { precio } from "@/lib/formato";
import { esPerfil, PERFILES, type Plan, type Riesgo } from "@/lib/planes";

export default function Planes({
  planes,
  decimales,
  alPoner,
}: {
  planes: Plan[];
  decimales: number;
  alPoner: (plan: Plan) => void;
}) {
  const [perfil, setPerfil] = useGuardado<Riesgo>("zentora-perfil-riesgo", "prudente", esPerfil);
  const vistos = planes.filter((p) => p.perfil === perfil);
  return (
    <section className="planes" aria-label="Planes de entrada">
      <ToggleButtonGroup
        className="segmentos"
        aria-label="Cuánto riesgo quieres asumir"
        selectionMode="single"
        disallowEmptySelection
        selectedKeys={[perfil]}
        onSelectionChange={(claves) => {
          const [clave] = claves;
          if (esPerfil(clave)) setPerfil(clave);
        }}
      >
        {PERFILES.map((p) => (
          <ToggleButton key={p.valor} id={p.valor} className="segmento">
            {p.texto}
          </ToggleButton>
        ))}
      </ToggleButtonGroup>

      {vistos.length === 0 && <p className="suave">Con este riesgo no hay ahora ningún plan que compense.</p>}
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
      <p className="suave nota-planes">
        Salen de las zonas del gráfico. No está comprobado que ganen: decides tú y apuntar no abre nada en tu bróker.
      </p>
    </section>
  );
}

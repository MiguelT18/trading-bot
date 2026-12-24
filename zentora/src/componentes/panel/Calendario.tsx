"use client";

// El mes a la vista: qué días acabaron en ganancia y cuáles en pérdida.
import { ChevronLeft, ChevronRight } from "lucide-react";
import { useState } from "react";
import { Button } from "react-aria-components";

import { Seccion } from "@/componentes/panel/Cifra";
import { resultado } from "@/lib/cuenta";
import { calendario, type Grupo } from "@/lib/estadisticas";

const SEMANA = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"];

export default function Calendario({ dias, className }: { dias: Grupo[]; className?: string }) {
  // Se abre en el mes del último día operado.
  const ultimo = dias.length ? new Date(`${dias[dias.length - 1].nombre}T12:00:00`) : new Date();
  const [salto, setSalto] = useState(0);
  const mes = new Date(ultimo.getFullYear(), ultimo.getMonth() + salto, 1);
  const nombre = mes.toLocaleDateString("es-ES", { month: "long", year: "numeric" });
  const mayor = Math.max(1, ...dias.map((d) => Math.abs(d.r)));

  return (
    <Seccion titulo="Días en ganancia y en pérdida" nota="Más color, más resultado" className={className}>
      <div className="mb-2 flex items-center justify-between">
        <Button className="icono" aria-label="Mes anterior" onPress={() => setSalto(salto - 1)}>
          <ChevronLeft size={18} aria-hidden />
        </Button>
        <strong aria-live="polite" className="first-letter:uppercase">{nombre}</strong>
        <Button className="icono" aria-label="Mes siguiente" onPress={() => setSalto(salto + 1)}>
          <ChevronRight size={18} aria-hidden />
        </Button>
      </div>
      <table className="w-full table-fixed border-separate border-spacing-1 text-center text-xs">
        <caption className="sr-only">Resultado de cada día de {nombre}</caption>
        <thead>
          <tr>
            {SEMANA.map((d) => (
              <th key={d} scope="col" abbr={d} className="font-normal text-muted-foreground">
                {d[0].toUpperCase()}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {calendario(dias, mes.getFullYear(), mes.getMonth()).map((semana, i) => (
            <tr key={i}>
              {semana.map((celda, j) => {
                const g = celda?.grupo;
                const fuerza = g ? Math.round(18 + (30 * Math.abs(g.r)) / mayor) : 0;
                return (
                  <td
                    key={j}
                    className={`h-12 rounded-md p-0.5 align-top ${celda ? "bg-muted" : ""}`}
                    style={g && g.r !== 0 ? { background: `color-mix(in oklab, var(--${g.r > 0 ? "sube" : "baja"}) ${fuerza}%, var(--superficie-2))` } : undefined}
                    title={g ? `${resultado(g.r)} en ${g.operaciones} ${g.operaciones === 1 ? "operación" : "operaciones"}` : undefined}
                  >
                    {celda && (
                      <>
                        <span className="block text-muted-foreground">{celda.numero}</span>
                        {g && <span className="block font-semibold">{resultado(g.r).replace(" R", "R")}</span>}
                      </>
                    )}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </Seccion>
  );
}

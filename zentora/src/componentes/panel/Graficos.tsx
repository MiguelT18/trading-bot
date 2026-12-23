"use client";

// Los gráficos del panel (shadcn/ui sobre Recharts): curva acumulada, resultado por día y por mercado.
import { Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, ReferenceLine, XAxis, YAxis } from "recharts";

import { ChartContainer, ChartTooltip, type ChartConfig } from "@/components/ui/chart";
import { resultado } from "@/lib/cuenta";
import type { Grupo, resumir } from "@/lib/estadisticas";
import { usd } from "@/lib/formato";

const CONFIG = { r: { label: "Resultado (R)", color: "var(--acento)" } } satisfies ChartConfig;
const color = (r: number) => (r < 0 ? "var(--baja)" : "var(--sube)");
const corta = (dia: string) => new Date(`${dia}T12:00:00`).toLocaleDateString("es-ES", { day: "numeric", month: "short" });
const cifra = (v: number) => v.toLocaleString("es-ES", { maximumFractionDigits: 1 });
const EJE = { tickLine: false, axisLine: false, tickMargin: 8 } as const;

function Globo({ active, payload, texto }: { active?: boolean; payload?: { payload: unknown }[]; texto: (fila: never) => string[] }) {
  if (!active || !payload?.length) return null;
  const [titulo, ...lineas] = texto(payload[0].payload as never);
  return (
    <div className="grid gap-1 rounded-lg border bg-muted px-3 py-2 text-xs">
      <strong>{titulo}</strong>
      {lineas.map((l) => (
        <span key={l}>{l}</span>
      ))}
    </div>
  );
}

type Punto = ReturnType<typeof resumir>["curva"][number];

export function Acumulado({ curva }: { curva: Punto[] }) {
  // Se parte de cero: con una sola operación también hay línea.
  const datos = [{ numero: 0, dia: "", mercado: "", r: 0, acumulado: 0 }, ...curva];
  return (
    <ChartContainer config={CONFIG} className="aspect-auto h-64 w-full">
      <AreaChart data={datos} accessibilityLayer margin={{ top: 8, right: 8, left: -8 }}>
        <CartesianGrid vertical={false} />
        <XAxis dataKey="numero" {...EJE} minTickGap={24} />
        <YAxis {...EJE} width={44} tickFormatter={cifra} />
        <ReferenceLine y={0} stroke="var(--suave)" />
        <ChartTooltip
          content={
            <Globo
              texto={(p: Punto) =>
                p.numero === 0 ? ["Inicio", "0 R"] : [`${corta(p.dia)} · ${p.mercado}`, `Operación: ${resultado(p.r)}`, `Acumulado: ${resultado(p.acumulado)}`]
              }
            />
          }
        />
        <Area dataKey="acumulado" type="linear" stroke="var(--color-r)" strokeWidth={2} fill="var(--color-r)" fillOpacity={0.12} isAnimationActive={false} />
      </AreaChart>
    </ChartContainer>
  );
}

export function PorDia({ dias }: { dias: Grupo[] }) {
  return (
    <ChartContainer config={CONFIG} className="aspect-auto h-64 w-full">
      <BarChart data={dias} accessibilityLayer margin={{ top: 8, right: 8, left: -8 }}>
        <CartesianGrid vertical={false} />
        <XAxis dataKey="nombre" {...EJE} minTickGap={24} tickFormatter={corta} />
        <YAxis {...EJE} width={44} tickFormatter={cifra} />
        <ReferenceLine y={0} stroke="var(--suave)" />
        <ChartTooltip cursor={{ fill: "var(--superficie-2)" }} content={<Globo texto={detalle(corta)} />} />
        <Bar dataKey="r" radius={4} maxBarSize={24} isAnimationActive={false}>
          {dias.map((d) => (
            <Cell key={d.nombre} fill={color(d.r)} />
          ))}
        </Bar>
      </BarChart>
    </ChartContainer>
  );
}

export function PorMercado({ grupos }: { grupos: Grupo[] }) {
  const datos = [...grupos].sort((a, b) => b.r - a.r);
  return (
    <ChartContainer config={CONFIG} className="aspect-auto w-full" style={{ height: Math.max(160, datos.length * 36 + 40) }}>
      <BarChart data={datos} layout="vertical" accessibilityLayer margin={{ right: 8 }}>
        <CartesianGrid horizontal={false} />
        <XAxis type="number" {...EJE} tickFormatter={cifra} />
        <YAxis type="category" dataKey="nombre" {...EJE} width={96} />
        <ReferenceLine x={0} stroke="var(--suave)" />
        <ChartTooltip cursor={{ fill: "var(--superficie-2)" }} content={<Globo texto={detalle((n) => n)} />} />
        <Bar dataKey="r" radius={4} maxBarSize={20} isAnimationActive={false}>
          {datos.map((d) => (
            <Cell key={d.nombre} fill={color(d.r)} />
          ))}
        </Bar>
      </BarChart>
    </ChartContainer>
  );
}

const detalle = (titulo: (nombre: string) => string) => (g: Grupo) => [
  titulo(g.nombre),
  `${resultado(g.r)} · ${usd(g.usd)}`,
  `${g.operaciones} ${g.operaciones === 1 ? "operación" : "operaciones"}`,
];

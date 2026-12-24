// Cómo operas y sobre qué preguntas: lo que no sale en los gráficos.
import { Seccion } from "@/componentes/panel/Cifra";
import { Table, TableBody, TableCell, TableHead, TableRow } from "@/components/ui/table";
import type { Perfil } from "@/lib/cuenta";
import { usd } from "@/lib/formato";

const lista = (pares: [string, number][]) => pares.map(([nombre, veces]) => `${nombre} (${veces})`).join(", ") || "—";
const dato = (valor: number | null, texto: (v: number) => string) => (valor === null ? "—" : texto(valor));

export default function Habitos({ habitos, className }: { habitos: Perfil; className?: string }) {
  const filas = [
    ["Operaciones apuntadas", `${habitos.operaciones} (${habitos.abiertas} abiertas)`],
    ["Compras / ventas", `${habitos.compras} / ${habitos.ventas}`],
    ["Objetivo por cada 1 arriesgado", dato(habitos.relacion_mediana, (v) => v.toLocaleString("es-ES"))],
    ["Pérdida prevista habitual", dato(habitos.perdida_mediana_usd, usd)],
    ["Con motivo escrito", dato(habitos.con_motivo_pct, (v) => `${v} %`)],
    ["Mercados que más apuntas", lista(habitos.mercados)],
    ["Temporalidades", lista(habitos.temporalidades)],
    ["Preguntas a Nexa", `${habitos.preguntas}`],
    ["Sobre qué preguntas", lista(habitos.preguntas_mercados)],
  ];
  return (
    <Seccion titulo="Tus hábitos" nota="De todo lo guardado, sin mirar el periodo" className={className}>
      <Table>
        <TableBody>
          {filas.map(([nombre, valor]) => (
            <TableRow key={nombre}>
              <TableHead scope="row" className="font-normal whitespace-normal text-muted-foreground">{nombre}</TableHead>
              <TableCell className="text-right whitespace-normal">{valor}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </Seccion>
  );
}

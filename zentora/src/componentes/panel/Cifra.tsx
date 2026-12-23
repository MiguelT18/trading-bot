// Las dos piezas del panel: una cifra con su explicación y una sección con título.
import type { ReactNode } from "react";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export function Cifra({ nombre, valor, nota, tono }: { nombre: string; valor: string; nota: string; tono?: "sube" | "baja" }) {
  return (
    <Card className="gap-1 border-0 p-4 shadow-none">
      <dt className="text-xs text-muted-foreground">{nombre}</dt>
      <dd className={`text-2xl font-semibold ${tono === "sube" ? "text-sube" : tono === "baja" ? "text-baja" : ""}`}>{valor}</dd>
      <dd className="text-xs text-muted-foreground">{nota}</dd>
    </Card>
  );
}

export function Seccion({ titulo, nota, children }: { titulo: string; nota?: string; children: ReactNode }) {
  return (
    <Card className="min-w-0 gap-3 border-0 py-4 shadow-none">
      <CardHeader className="gap-1 px-4">
        <CardTitle>
          <h2 className="text-base">{titulo}</h2>
        </CardTitle>
        {nota && <CardDescription className="text-xs">{nota}</CardDescription>}
      </CardHeader>
      <CardContent className="px-4">{children}</CardContent>
    </Card>
  );
}

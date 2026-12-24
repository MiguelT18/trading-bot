// Las dos piezas del panel: una cifra con su explicación y una sección con título.
import type { ReactNode } from "react";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils";

type Propias = { nombre: string; valor: string; nota: string; tono?: "sube" | "baja"; className?: string; children?: ReactNode };

export function Cifra({ nombre, valor, nota, tono, className, children }: Propias) {
  return (
    <Card className={cn("min-w-0 justify-between gap-2 border-0 p-4 shadow-none", className)}>
      <h2 className="text-sm text-muted-foreground">{nombre}</h2>
      <p className={cn("text-3xl font-semibold tabular-nums", tono === "sube" && "text-sube", tono === "baja" && "text-baja")}>{valor}</p>
      {children}
      <p className="text-xs text-muted-foreground">{nota}</p>
    </Card>
  );
}

export function Seccion({ titulo, nota, className, children }: { titulo: string; nota?: string; className?: string; children: ReactNode }) {
  return (
    <Card className={cn("min-w-0 gap-3 border-0 py-4 shadow-none", className)}>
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

"use client";

// La silueta del perfil mientras carga: la misma rejilla, con barras donde irán el texto y los gráficos.
import { ArrowLeft } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

import { Card } from "@/components/ui/card";
import { HUECO, REJILLA } from "@/componentes/panel/rejilla";
import { cn } from "@/lib/utils";

const CAJA = "gap-3 border-0 p-4 shadow-none";

export default function Esqueleto() {
  // El aviso se escribe después de montar: un lector de pantalla solo anuncia lo que cambia.
  const [aviso, setAviso] = useState("");
  useEffect(() => {
    const espera = setTimeout(() => setAviso("Cargando tu perfil…"), 100);
    return () => clearTimeout(espera);
  }, []);

  const cifra = (clase: string, clave: number) => (
    <Card key={clave} className={cn(CAJA, clase)}>
      <h2 className="w-1/2 text-sm">&nbsp;</h2>
      <p className="w-2/3 text-3xl">&nbsp;</p>
      <p className="w-4/5 text-xs">&nbsp;</p>
    </Card>
  );
  const bloque = (clase: string, alto: string) => (
    <Card className={cn(CAJA, clase)}>
      <h2 className="w-2/5 text-base">&nbsp;</h2>
      <div className={cn("relleno grow", alto)} />
    </Card>
  );

  return (
    <>
      <p className="sr-only" role="status">
        {aviso}
      </p>
      <div className={cn("esqueleto", REJILLA)} aria-busy="true" aria-hidden="true" inert>
        {bloque(HUECO.principal, "min-h-72")}
        {cifra(HUECO.lado, 1)}
        {cifra(HUECO.lado, 2)}
        {[3, 4, 5].map((n) => cifra(HUECO.tercio, n))}
        {bloque(HUECO.calendario, "min-h-72")}
        {bloque(HUECO.grafico, "min-h-48")}
        {bloque(HUECO.grafico, "min-h-40")}
      </div>
    </>
  );
}

/** La página entera, para cuando aún no se sabe quién ha entrado. */
export function PaginaCargando() {
  return (
    <main className="tablero-perfil">
      <div className="mx-auto grid max-w-6xl gap-4 p-4 pb-12">
        <header className="flex min-h-11 items-center">
          <Link href="/app" className="control text-foreground no-underline">
            <ArrowLeft size={16} aria-hidden /> Gráfico
          </Link>
        </header>
        <Esqueleto />
      </div>
    </main>
  );
}

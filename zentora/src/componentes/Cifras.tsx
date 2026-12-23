"use client";

// Lo que se pierde y se gana: con signo, icono y palabras, no solo con color.
import { TrendingDown, TrendingUp } from "lucide-react";

import type { Ficha } from "@/lib/api";
import { usd } from "@/lib/formato";

export function Pierdes({ ficha, etiqueta = "Pierdes" }: { ficha: Ficha; etiqueta?: string }) {
  return (
    <p className="cifra pierde">
      <span>
        <TrendingDown size={14} aria-hidden /> {etiqueta}
      </span>
      <strong>−{usd(ficha.perdida)}</strong>
    </p>
  );
}

export function Ganas({ ficha, etiqueta = "Ganas" }: { ficha: Ficha; etiqueta?: string }) {
  if (ficha.ganancia === null) return null;
  return (
    <p className="cifra gana">
      <span>
        <TrendingUp size={14} aria-hidden /> {etiqueta}
      </span>
      <strong>+{usd(ficha.ganancia)}</strong>
    </p>
  );
}

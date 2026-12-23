"use client";

// Casilla propia sobre React Aria: el control del navegador queda oculto y sigue viajando en el formulario.
import { Check } from "lucide-react";
import type { ReactNode } from "react";
import { Checkbox } from "react-aria-components";

export default function Casilla({ name, children, ayuda }: { name: string; children: ReactNode; ayuda?: string }) {
  return (
    <Checkbox name={name} className="casilla">
      <span className="caja" aria-hidden>
        <Check size={14} strokeWidth={3} />
      </span>
      <span>
        {children}
        {ayuda && <small>{ayuda}</small>}
      </span>
    </Checkbox>
  );
}

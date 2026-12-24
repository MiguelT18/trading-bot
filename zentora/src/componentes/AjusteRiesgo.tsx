"use client";

// Cuánto riesgo asume Nexa al proponer entradas y con qué tono responde. Vale para las preguntas siguientes.
import { Gauge } from "lucide-react";
import { ToggleButton, ToggleButtonGroup } from "react-aria-components";

import { leerGuardado, useGuardado } from "@/lib/guardado";
import { CLAVE_RIESGO, esPerfil, PERFILES, RIESGO_INICIAL, type Riesgo } from "@/lib/planes";

// Se lee al preguntar: así vale lo último elegido sin pasar el dato por toda la pantalla.
export const riesgoGuardado = () => leerGuardado<Riesgo>(localStorage.getItem(CLAVE_RIESGO), RIESGO_INICIAL, esPerfil);

export default function AjusteRiesgo() {
  const [riesgo, setRiesgo] = useGuardado<Riesgo>(CLAVE_RIESGO, RIESGO_INICIAL, esPerfil);
  return (
    <>
      <p className="titulo-ajuste">
        <Gauge size={20} aria-hidden /> Riesgo que asume Nexa
      </p>
      <ToggleButtonGroup
        className="riesgos"
        aria-label="Riesgo que asume Nexa"
        selectionMode="single"
        disallowEmptySelection
        selectedKeys={[riesgo]}
        onSelectionChange={(claves) => {
          const [clave] = claves;
          if (esPerfil(clave)) setRiesgo(clave);
        }}
      >
        {PERFILES.map((p, nivel) => (
          <ToggleButton key={p.valor} id={p.valor} className="riesgo">
            {/* El nivel se ve sin leer: una, dos o tres barras encendidas. */}
            <span className="barras" aria-hidden>
              {PERFILES.map((_, i) => (
                <i key={i} data-llena={i <= nivel || undefined} />
              ))}
            </span>
            {p.texto}
          </ToggleButton>
        ))}
      </ToggleButtonGroup>
      <p className="nota" aria-live="polite">
        {PERFILES.find((p) => p.valor === riesgo)!.cuando}
      </p>
    </>
  );
}

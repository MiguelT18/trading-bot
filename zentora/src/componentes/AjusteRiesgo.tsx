"use client";

// Cuánto riesgo asume Nexa al proponer entradas y con qué tono responde. Vale para las preguntas siguientes.
import { ToggleButton, ToggleButtonGroup } from "react-aria-components";

import { leerGuardado, useGuardado } from "@/lib/guardado";
import { CLAVE_RIESGO, esPerfil, PERFILES, RIESGO_INICIAL, type Riesgo } from "@/lib/planes";

// Se lee al preguntar: así vale lo último elegido sin pasar el dato por toda la pantalla.
export const riesgoGuardado = () => leerGuardado<Riesgo>(localStorage.getItem(CLAVE_RIESGO), RIESGO_INICIAL, esPerfil);

export default function AjusteRiesgo() {
  const [riesgo, setRiesgo] = useGuardado<Riesgo>(CLAVE_RIESGO, RIESGO_INICIAL, esPerfil);
  return (
    <>
      <p>Riesgo que asume Nexa</p>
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
        {PERFILES.map((p) => (
          <ToggleButton key={p.valor} id={p.valor} className="riesgo">
            <strong>{p.texto}</strong>
            <span>{p.cuando}</span>
          </ToggleButton>
        ))}
      </ToggleButtonGroup>
      <p className="nota">Cambia el tono de Nexa y los planes que te propone desde la siguiente pregunta.</p>
    </>
  );
}

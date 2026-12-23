"use client";

// Ajustes avanzados. De momento solo el modelo del chat (E7.4-b): por defecto «Automático».
import { ChevronDown } from "lucide-react";
import { Button, Disclosure, DisclosurePanel, Heading, Switch } from "react-aria-components";

import Selector from "@/componentes/Selector";
import { siNo, useGuardado } from "@/lib/guardado";

export const AUTOMATICO = "";
const CLAVE = "automatico"; // El selector no admite una clave vacía.

export default function Ajustes({
  modelos,
  modelo,
  alElegir,
  confirmar,
  alConfirmar,
}: {
  modelos: string[];
  modelo: string;
  alElegir: (modelo: string) => void;
  confirmar: boolean;
  alConfirmar: (confirmar: boolean) => void;
}) {
  const [abierto, setAbierto] = useGuardado("zentora-avanzadas", false, siNo);

  return (
    <div className="ajustes">
      <h2>Ajustes</h2>
      <Switch className="interruptor entre" isSelected={confirmar} onChange={alConfirmar}>
        Preguntar antes de quitar una operación
        <span className="riel" aria-hidden />
      </Switch>
      <Disclosure className="desplegable" isExpanded={abierto} onExpandedChange={setAbierto}>
        <Heading level={3}>
          <Button slot="trigger" className="control">
            Opciones avanzadas
            <ChevronDown size={16} aria-hidden />
          </Button>
        </Heading>
        <DisclosurePanel>
          <p>Modelo del chat</p>
          <Selector
            etiqueta="Modelo del chat"
            valor={modelo || CLAVE}
            opciones={[{ valor: CLAVE, texto: "Automático" }, ...modelos.map((m) => ({ valor: m, texto: m }))]}
            alElegir={(nuevo) => alElegir(nuevo === CLAVE ? AUTOMATICO : nuevo)}
          />
          <p className="suave">
            Automático usa el primero de la lista y, si falla, pasa a los demás. Si eliges uno, va primero y los demás
            quedan de reserva. Todos son gratuitos; cada proveedor tiene su propio cupo de preguntas.
          </p>
        </DisclosurePanel>
      </Disclosure>
    </div>
  );
}

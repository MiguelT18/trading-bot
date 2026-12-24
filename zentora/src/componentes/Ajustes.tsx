"use client";

// Ajustes avanzados. De momento solo el modelo del chat (E7.4-b): por defecto «Automático».
import { ChevronDown, LogOut, Moon, Sun, UserRound } from "lucide-react";
import { useRouter } from "next/navigation";
import { Button, Disclosure, DisclosurePanel, Heading, Switch } from "react-aria-components";

import { useCuenta } from "@/componentes/Acceso";
import AjusteRiesgo from "@/componentes/AjusteRiesgo";
import Selector from "@/componentes/Selector";
import { useAmplia } from "@/lib/disposicion";
import { siNo, useGuardado } from "@/lib/guardado";
import { ponerTema, useTema } from "@/lib/tema";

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

  const amplia = useAmplia();
  const cuenta = useCuenta();
  const tema = useTema();
  const router = useRouter();

  return (
    <div className="ajustes">
      <h2>Ajustes</h2>
      {/* En móvil la barra no lleva la cuenta: está aquí. */}
      {!amplia && cuenta && (
        <section className="grupo" aria-label="Tu cuenta">
          <h3>Tu cuenta</h3>
          <p>
            <strong>{cuenta.usuario.nombre}</strong> <span className="suave">{cuenta.usuario.usuario}</span>
          </p>
          <Button className="control" onPress={() => router.push("/perfil")}>
            <UserRound size={16} aria-hidden /> Mi perfil
          </Button>
          <Button className="control" onPress={() => ponerTema(tema === "claro" ? "oscuro" : "claro")}>
            {tema === "claro" ? <Moon size={16} aria-hidden /> : <Sun size={16} aria-hidden />}
            {tema === "claro" ? "Tema oscuro" : "Tema claro"}
          </Button>
          <Button className="control" onPress={cuenta.salir}>
            <LogOut size={16} aria-hidden /> Cerrar sesión
          </Button>
        </section>
      )}
      <section className="grupo" aria-label="Tus operaciones">
        <h3>Tus operaciones</h3>
        <Switch className="interruptor" isSelected={confirmar} onChange={alConfirmar}>
          Preguntar antes de quitar una operación
          <span className="riel" aria-hidden />
        </Switch>
        <p className="nota">Evita que la quites sin querer.</p>
      </section>
      <section className="grupo" aria-label="Chat de Nexa">
        <h3>Chat de Nexa</h3>
        <AjusteRiesgo />
        <Disclosure className="desplegable" isExpanded={abierto} onExpandedChange={setAbierto}>
          <Heading level={4}>
            <Button slot="trigger" className="control avanzadas">
              Opciones avanzadas
              <ChevronDown className="flecha" size={16} aria-hidden />
            </Button>
          </Heading>
          <DisclosurePanel>
            <div className="dentro">
              <p>Modelo del chat</p>
              <Selector
                etiqueta="Modelo del chat"
                valor={modelo || CLAVE}
                opciones={[{ valor: CLAVE, texto: "Automático" }, ...modelos.map((m) => ({ valor: m, texto: m }))]}
                alElegir={(nuevo) => alElegir(nuevo === CLAVE ? AUTOMATICO : nuevo)}
              />
              <p className="nota">
                Automático usa el primero de la lista y, si falla, pasa a los demás. Si eliges uno, va primero y los
                demás quedan de reserva. Todos son gratuitos; cada proveedor tiene su propio cupo de preguntas.
              </p>
            </div>
          </DisclosurePanel>
        </Disclosure>
      </section>
    </div>
  );
}

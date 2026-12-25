"use client";

// Ajustes: el riesgo que asume Nexa, las capas del gráfico, confirmar al quitar y el modelo del chat (E7.4-b, por defecto «Automático»).
import { Bot, LogOut, Moon, ShieldCheck, Sun, UserRound } from "lucide-react";
import { useRouter } from "next/navigation";
import { Button, Switch } from "react-aria-components";

import { useCuenta } from "@/componentes/Acceso";
import AjusteRiesgo from "@/componentes/AjusteRiesgo";
import { AjusteCapas } from "@/componentes/Analisis";
import Ayuda from "@/componentes/Ayuda";
import Selector from "@/componentes/Selector";
import { useAmplia } from "@/lib/disposicion";
import type { Capas } from "@/lib/api";
import { ponerTema, useTema } from "@/lib/tema";

export const AUTOMATICO = "";
const CLAVE = "automatico"; // El selector no admite una clave vacía.

export default function Ajustes({
  modelos,
  modelo,
  alElegir,
  confirmar,
  alConfirmar,
  capas,
  setCapas,
}: {
  modelos: string[];
  modelo: string;
  alElegir: (modelo: string) => void;
  confirmar: boolean;
  alConfirmar: (confirmar: boolean) => void;
  capas: Capas;
  setCapas: (capas: Capas) => void;
}) {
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
          <p>
            <strong>{cuenta.usuario.nombre}</strong> <span className="suave">{cuenta.usuario.usuario}</span>
          </p>
          <div className="acciones-cuenta">
            <Button className="control" onPress={() => router.push("/perfil")}>
              <UserRound size={20} aria-hidden /> Mi perfil
            </Button>
            <Button className="control" onPress={() => ponerTema(tema === "claro" ? "oscuro" : "claro")}>
              {tema === "claro" ? <Moon size={20} aria-hidden /> : <Sun size={20} aria-hidden />}
              {tema === "claro" ? "Tema oscuro" : "Tema claro"}
            </Button>
            <Button className="control salir" onPress={cuenta.salir}>
              <LogOut size={20} aria-hidden /> Salir
            </Button>
          </div>
        </section>
      )}
      <section className="grupo" aria-label="Riesgo que asume Nexa">
        <AjusteRiesgo />
      </section>
      <section className="grupo" aria-label="Capas del gráfico">
        <AjusteCapas capas={capas} setCapas={setCapas} />
      </section>
      <section className="grupo" aria-label="Otros ajustes">
        <Switch className="interruptor" isSelected={confirmar} onChange={alConfirmar}>
          <ShieldCheck size={20} aria-hidden />
          <span className="nombre">Confirmar al quitar</span>
          <span className="riel" aria-hidden />
        </Switch>
        <div className="fila-ajuste">
          <Bot size={20} aria-hidden />
          <span className="nombre">Modelo del chat</span>
          <Ayuda nombre="Qué modelo usa el chat">
            Automático usa el primero de la lista y, si falla, pasa a los demás. Si eliges uno, va primero y los demás
            quedan de reserva. Todos son gratuitos; cada proveedor tiene su propio cupo de preguntas.
          </Ayuda>
        </div>
        <Selector
          etiqueta="Modelo del chat"
          valor={modelo || CLAVE}
          opciones={[{ valor: CLAVE, texto: "Automático" }, ...modelos.map((m) => ({ valor: m, texto: m }))]}
          alElegir={(nuevo) => alElegir(nuevo === CLAVE ? AUTOMATICO : nuevo)}
        />
      </section>
    </div>
  );
}

// La página del perfil del trader: su rendimiento, sus días y sus operaciones.
import type { Metadata } from "next";

import Acceso from "@/componentes/Acceso";
import Panel from "@/componentes/panel/Panel";

import "./panel.css";

export const metadata: Metadata = { title: "Tu perfil · Zentora" };

export default function PaginaPerfil() {
  return (
    <Acceso>
      <Panel />
    </Acceso>
  );
}

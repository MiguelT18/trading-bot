// La presentación pública de Zentora: se ve sin iniciar sesión.
import type { Metadata } from "next";

import Presentacion from "@/componentes/presentacion/Presentacion";

export const metadata: Metadata = {
  title: "Zentora: tu gráfico y tu riesgo, antes de operar",
  description: "Gráfico en vivo, ficha de riesgo y Nexa, una guía que explica lo que se ve. No predice ni opera.",
};

export default function Portada() {
  return <Presentacion />;
}

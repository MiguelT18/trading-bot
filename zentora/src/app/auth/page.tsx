// El acceso: usuario y contraseña. Con la sesión abierta pasa directo a la app.
import type { Metadata } from "next";

import { Puerta } from "@/componentes/Acceso";

export const metadata: Metadata = { title: "Iniciar sesión · Zentora" };

export default function Auth() {
  return <Puerta />;
}

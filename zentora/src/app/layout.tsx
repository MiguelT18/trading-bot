import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";

import "@fontsource-variable/figtree/wght.css"; // Va dentro de la app: no se pide a Google.
import "./globals.css";

export const metadata: Metadata = { title: "Zentora" };
export const viewport: Viewport = {
  colorScheme: "dark",
  themeColor: "#0b0c10",
  viewportFit: "cover",
  interactiveWidget: "resizes-content", // El teclado del móvil no tapa el campo del chat.
};

export default function Disposicion({ children }: { children: ReactNode }) {
  return (
    <html lang="es">
      <body>{children}</body>
    </html>
  );
}

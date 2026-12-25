import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";

import "@fontsource-variable/figtree/wght.css"; // Va dentro de la app: no se pide a Google.
import "./globals.css";
import { PREVIA } from "@/lib/puerta";

export const metadata: Metadata = {
  title: "Zentora",
  // El SVG sigue el tema del sistema; el PNG es para los navegadores que no lo admiten.
  icons: {
    icon: [
      { url: "/marca/icono-192.png", sizes: "192x192", type: "image/png" },
      { url: "/marca/favicon.svg", type: "image/svg+xml" },
    ],
    apple: "/marca/icono-180.png",
  },
};
export const viewport: Viewport = {
  colorScheme: "dark light",
  themeColor: "#0b0c10",
  viewportFit: "cover",
  interactiveWidget: "resizes-content", // El teclado del móvil no tapa el campo del chat.
};

// Antes de la primera pintura: sin esto, quien eligió el claro vería un destello oscuro al cargar.
const TEMA = 'try{if(localStorage.getItem("zentora-tema")==="claro")document.documentElement.dataset.tema="claro"}catch{}';

export default function Disposicion({ children }: { children: ReactNode }) {
  return (
    <html lang="es" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: TEMA }} />
        <script dangerouslySetInnerHTML={{ __html: PREVIA }} />
      </head>
      <body>{children}</body>
    </html>
  );
}

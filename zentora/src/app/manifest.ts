// Nombre e iconos con los que el móvil guarda la app en la pantalla de inicio (DEC-080).
import type { MetadataRoute } from "next";

export default function manifiesto(): MetadataRoute.Manifest {
  return {
    name: "Zentora",
    short_name: "Zentora",
    start_url: "/app",
    background_color: "#0b0c10",
    theme_color: "#0b0c10",
    icons: [192, 512].map((lado) => ({ src: `/marca/icono-${lado}.png`, sizes: `${lado}x${lado}`, type: "image/png" })),
  };
}

"use client";

// Los titulares recientes del mercado que se está mirando, con su fuente y su enlace.
import { ExternalLink, Newspaper } from "lucide-react";
import { useEffect, useState } from "react";

import { pedir } from "@/lib/api";
import { hace, limpiarNoticias, type Noticia } from "@/lib/noticias";

const REFRESCO_MS = 5 * 60_000;

export default function Noticias({ mercado }: { mercado: string }) {
  const [vistas, setVistas] = useState<{ mercado: string; noticias: Noticia[] }>();

  useEffect(() => {
    const control = new AbortController();
    const cargar = () =>
      pedir<unknown>(`/api/noticias?mercado=${encodeURIComponent(mercado)}`, control.signal)
        .then((datos) => setVistas({ mercado, noticias: limpiarNoticias(datos) }))
        .catch(() => {}); // Sin ellas la app sigue igual; se reintenta en el próximo refresco.
    cargar();
    const cada = setInterval(cargar, REFRESCO_MS);
    return () => {
      control.abort();
      clearInterval(cada);
    };
  }, [mercado]);

  // Las de otro mercado no se enseñan mientras llegan las de este.
  if (vistas?.mercado !== mercado || vistas.noticias.length === 0) return null;
  const ahora = Date.now();
  return (
    <section className="eventos noticias" aria-label={`Noticias de ${mercado}`}>
      <h3>
        <Newspaper size={16} aria-hidden />
        Noticias
      </h3>
      <ul>
        {vistas.noticias.map((n) => (
          <li key={n.enlace}>
            <a href={n.enlace} target="_blank" rel="noopener noreferrer">
              {n.titulo} <ExternalLink size={12} aria-hidden />
              <span className="solo-lectores">(se abre en otra pestaña)</span>
            </a>
            <span className="suave">
              {n.fuente} · {hace(n.hora, ahora)}
            </span>
          </li>
        ))}
      </ul>
      <p>Son titulares de terceros: no dicen hacia dónde irá el precio.</p>
    </section>
  );
}

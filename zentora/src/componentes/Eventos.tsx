"use client";

// Los próximos datos de EE. UU., junto a la operación: conviene saberlo antes de arriesgar.
import { CalendarClock } from "lucide-react";
import { useEffect, useState } from "react";

import { pedir } from "@/lib/api";
import { cuando, inminente, type Evento } from "@/lib/eventos";

const REFRESCO_MS = 10 * 60_000;

export function useEventos() {
  const [eventos, setEventos] = useState<Evento[]>([]);
  useEffect(() => {
    const control = new AbortController();
    const cargar = () =>
      pedir<{ eventos: Evento[] }>("/api/eventos", control.signal)
        .then((r) => setEventos(r.eventos))
        .catch(() => {}); // Sin ellos la app sigue igual; se reintenta en el próximo refresco.
    cargar();
    const cada = setInterval(cargar, REFRESCO_MS);
    return () => {
      control.abort();
      clearInterval(cada);
    };
  }, []);
  return eventos;
}

export default function Eventos({ eventos }: { eventos: Evento[] }) {
  if (eventos.length === 0) return null;
  const ahora = Date.now();
  return (
    <section className="eventos" aria-label="Próximos datos de EE. UU.">
      <h3>
        <CalendarClock size={16} aria-hidden />
        Próximos datos
      </h3>
      <ul>
        {eventos.map((evento) => (
          <li key={`${evento.tipo}-${evento.hora}`} className={inminente(evento, ahora) ? "inminente" : undefined}>
            <span>{evento.nombre}</span>
            <time dateTime={new Date(evento.hora * 1000).toISOString()}>{cuando(evento.hora, ahora)}</time>
          </li>
        ))}
      </ul>
      {eventos.some((e) => inminente(e, ahora)) && (
        <p>Alrededor de esa hora el precio puede dar saltos y el stop ejecutarse peor de lo previsto.</p>
      )}
    </section>
  );
}

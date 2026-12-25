"use client";

// La presentación pública: portada con vídeo, Zentora y Nexa, lo que no hace y la lista de espera.
import { Ban } from "lucide-react";
import { useState } from "react";

import css from "./inicio.module.css";
import ListaEspera from "./ListaEspera";
import Portada from "./Portada";
import Tarjetas from "./Tarjetas";

const NO_HACE = ["No predice ni te dice cuándo entrar.", "No abre ni cierra operaciones.", "No ha demostrado dar ventaja."];

export default function Presentacion() {
  const [bloqueado, setBloqueado] = useState<boolean | null>(null);
  return (
    <main className={css.pagina} data-bloqueada={bloqueado || undefined}>
      <Portada bloqueado={bloqueado} alBloquear={setBloqueado} />
      <div inert={bloqueado === true}>
        <Tarjetas />
        <section className={css.limites} aria-labelledby="titulo-limites">
          <h2 id="titulo-limites">Lo que no hace</h2>
          <ul>
            {NO_HACE.map((texto) => (
              <li key={texto}>
                <Ban size={22} aria-hidden />
                {texto}
              </li>
            ))}
          </ul>
        </section>
        <ListaEspera />
      </div>
    </main>
  );
}

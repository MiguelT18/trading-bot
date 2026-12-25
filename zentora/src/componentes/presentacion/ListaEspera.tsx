"use client";

// El formulario de la lista de espera: nombre y correo. Apuntarse no crea una cuenta.
import { CircleCheck, LoaderCircle } from "lucide-react";
import Link from "next/link";
import { useState, type FormEvent } from "react";

import { enviar, validar, type Errores } from "@/lib/lista";

import css from "./inicio.module.css";

const CAMPOS = [
  { id: "nombre", etiqueta: "Nombre completo", tipo: "text", completar: "name", maximo: 120 },
  { id: "correo", etiqueta: "Correo", tipo: "email", completar: "email", maximo: 254 },
] as const;

export default function ListaEspera() {
  const [datos, setDatos] = useState({ nombre: "", correo: "", web: "" });
  const [errores, setErrores] = useState<Errores>({});
  const [estado, setEstado] = useState<"libre" | "enviando" | "hecho">("libre");
  const [fallo, setFallo] = useState("");

  const apuntar = async (evento: FormEvent<HTMLFormElement>) => {
    evento.preventDefault();
    if (estado === "enviando") return;
    const malos = validar(datos);
    setErrores(malos);
    setFallo("");
    const primero = CAMPOS.find((c) => malos[c.id]);
    if (primero) return (evento.currentTarget.elements.namedItem(primero.id) as HTMLInputElement).focus();
    setEstado("enviando");
    const aviso = await enviar(datos);
    setFallo(aviso ?? "");
    setEstado(aviso ? "libre" : "hecho");
  };

  return (
    <section id="lista" className={css.lista} aria-labelledby="titulo-lista">
      <h2 id="titulo-lista">Únete a la lista de espera</h2>
      <p>El acceso es por invitación. Apuntarte no crea una cuenta.</p>
      {estado === "hecho" ? (
        <p className={css.hecho} role="status" tabIndex={-1} ref={(nodo) => nodo?.focus({ preventScroll: true })}>
          <CircleCheck size={28} aria-hidden />
          Solicitud recibida. Si te aceptamos, te escribiremos con tu acceso.
        </p>
      ) : (
        <form noValidate onSubmit={apuntar}>
          {CAMPOS.map((c) => (
            <div key={c.id} className={css.campo}>
              <label htmlFor={c.id}>{c.etiqueta}</label>
              <input
                id={c.id}
                name={c.id}
                type={c.tipo}
                autoComplete={c.completar}
                maxLength={c.maximo}
                spellCheck={false}
                required
                value={datos[c.id]}
                aria-invalid={errores[c.id] ? true : undefined}
                aria-describedby={errores[c.id] ? `${c.id}-error` : undefined}
                onChange={(e) => setDatos({ ...datos, [c.id]: e.target.value })}
              />
              {errores[c.id] && <span id={`${c.id}-error`}>{errores[c.id]}</span>}
            </div>
          ))}
          {/* Campo trampa: una persona no lo ve ni llega a él con el teclado. */}
          <div className={css.trampa} aria-hidden>
            <label>
              Deja esto vacío
              <input name="web" tabIndex={-1} autoComplete="off" value={datos.web} onChange={(e) => setDatos({ ...datos, web: e.target.value })} />
            </label>
          </div>
          <button type="submit" className={css.boton} disabled={estado === "enviando"}>
            {estado === "enviando" && <LoaderCircle size={18} className={css.gira} aria-hidden />}
            {estado === "enviando" ? "Enviando…" : "Unirme a la lista"}
          </button>
          <p className={css.fallo} role="alert">{fallo}</p>
        </form>
      )}
      <p className={css.uso}>Usamos tu nombre y tu correo solo para revisar tu solicitud y responderte.</p>
      <footer>
        <p>
          Operar puede hacerte perder dinero. Zentora no es asesoramiento. <Link href="/terminos">Términos y condiciones</Link>
        </p>
      </footer>
    </section>
  );
}

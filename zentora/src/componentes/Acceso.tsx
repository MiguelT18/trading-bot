"use client";

// La puerta de entrada: sin iniciar sesión no se ve Zentora (ni chat ni operaciones).
import { Eye, EyeOff, LoaderCircle } from "lucide-react";
import Link from "next/link";
import { createContext, useCallback, useContext, useEffect, useState, type FormEvent, type ReactNode } from "react";
import { FieldError, Form, Input, Label, TextField } from "react-aria-components";

import Casilla from "@/componentes/Casilla";
import Logo from "@/componentes/Logo";
import { pedir } from "@/lib/api";
import { olvidarCharlas } from "@/lib/conversaciones";
import { enviar, leerSesion, SESION_TERMINADA, type Sesion, type Usuario } from "@/lib/cuenta";

const REINTENTO_MS = 3000;

type Cuenta = {
  usuario: Usuario;
  salir: () => void;
  foto: string | null;
  ponerFoto: (foto: string | null) => void;
  /** Tras cambiar el nombre o el usuario. */
  actualizar: (usuario: Usuario) => void;
};
const Contexto = createContext<Cuenta | null>(null);
/** null solo fuera de la puerta de entrada. */
export const useCuenta = () => useContext(Contexto);

export default function Acceso({ children, espera }: { children: ReactNode; espera?: ReactNode }) {
  const [sesion, setSesion] = useState<Sesion>();
  const [fallo, setFallo] = useState("");
  const [foto, setFoto] = useState<string | null>(null);
  const quien = sesion?.usuario?.usuario;

  // La foto aparte: la sesión se comprueba a menudo y no hace falta traerla cada vez.
  useEffect(() => {
    setFoto(null);
    if (quien) pedir<{ foto: string | null }>("/api/cuenta").then((d) => setFoto(d.foto), () => {});
  }, [quien]);

  const comprobar = useCallback(async () => {
    try {
      setSesion(await leerSesion());
      setFallo("");
    } catch (error) {
      setFallo((error as Error).message);
    }
  }, []);

  useEffect(() => {
    void comprobar();
    addEventListener(SESION_TERMINADA, comprobar);
    return () => removeEventListener(SESION_TERMINADA, comprobar);
  }, [comprobar]);

  // Mientras Nexa no conteste no se sabe si hace falta entrar.
  useEffect(() => {
    if (sesion || !fallo) return;
    const espera = setInterval(comprobar, REINTENTO_MS);
    return () => clearInterval(espera);
  }, [sesion, fallo, comprobar]);

  async function salir() {
    await enviar("/api/sesion/salir", {}).catch(() => {});
    olvidarCharlas();
    await comprobar();
  }

  if (!sesion) {
    if (espera && !fallo) return espera;
    return (
      <main className="acceso">
        <p className="suave conectando" role="status">
          <LoaderCircle className="girando" size={20} aria-hidden /> {fallo ? `${fallo} Reintentando…` : "Cargando…"}
        </p>
      </main>
    );
  }
  if (!sesion.usuario) {
    return <Entrada activa={sesion.activa} alEntrar={(usuario) => setSesion({ activa: true, usuario })} />;
  }
  const actualizar = ({ usuario, nombre }: Usuario) => setSesion({ activa: true, usuario: { usuario, nombre } });
  return (
    <Contexto.Provider value={{ usuario: sesion.usuario, salir, foto, ponerFoto: setFoto, actualizar }}>
      {children}
    </Contexto.Provider>
  );
}

function Entrada({ activa, alEntrar }: { activa: boolean; alEntrar: (usuario: Usuario) => void }) {
  const [ver, setVer] = useState(false);
  const [entrando, setEntrando] = useState(false);
  const [error, setError] = useState("");

  async function entrar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    const datos = new FormData(evento.currentTarget);
    setEntrando(true);
    setError("");
    try {
      const { usuario } = await enviar<{ usuario: Usuario }>("/api/sesion", {
        usuario: datos.get("usuario"),
        contrasena: datos.get("contrasena"),
        recordar: datos.has("recordar"),
      });
      alEntrar(usuario);
    } catch (fallo) {
      setError((fallo as Error).message);
      setEntrando(false);
    }
  }

  return (
    <main className="acceso puerta">
      <header className="marca">
        <h1>
          <Logo alto={44} />
        </h1>
        <p>El gráfico en vivo y una guía que te explica lo que pasó. No predice ni opera.</p>
        <Link href="/inicio">Ver la presentación</Link>
      </header>

      <Form className="formulario" onSubmit={entrar} aria-labelledby="titulo-entrar">
        <h2 id="titulo-entrar">Iniciar sesión</h2>
        {!activa && (
          <p className="error" role="alert">
            Nexa todavía no tiene las cuentas activas. Sigue «Cómo se configura» en docs/18-cuenta-y-perfil.md y reinicia
            la API.
          </p>
        )}
        <TextField className="dato" name="usuario" isRequired maxLength={60} autoComplete="username">
          <Label>Usuario</Label>
          <Input autoCapitalize="none" autoCorrect="off" spellCheck={false} enterKeyHint="next" />
          <FieldError className="error">Escribe tu usuario.</FieldError>
        </TextField>
        <TextField
          className="dato"
          name="contrasena"
          type={ver ? "text" : "password"}
          isRequired
          maxLength={200}
          autoComplete="current-password"
        >
          <Label>Contraseña</Label>
          {/* El ojo va dentro del campo: es una ayuda suya, no otra acción del formulario. */}
          <div className="con-boton">
            <Input autoCapitalize="none" spellCheck={false} enterKeyHint="go" />
            <button type="button" aria-pressed={ver} aria-label="Mostrar la contraseña" onClick={() => setVer(!ver)}>
              {ver ? <EyeOff size={18} aria-hidden /> : <Eye size={18} aria-hidden />}
            </button>
          </div>
          <FieldError className="error">Escribe tu contraseña.</FieldError>
        </TextField>
        <Casilla name="recordar" ayuda="No la marques en un equipo compartido.">
          Recordarme durante 30 días
        </Casilla>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <button type="submit" className="control principal" disabled={entrando || !activa}>
          {entrando ? "Entrando…" : "Entrar"}
        </button>
        <p className="legales">
          Al entrar aceptas los <Link href="/terminos">Términos y condiciones</Link>.
        </p>
      </Form>

      <section className="cuenta-nueva" aria-labelledby="titulo-cuenta">
        <h2 id="titulo-cuenta">¿No tienes cuenta?</h2>
        <ol>
          <li>Envía tu nombre completo y tu correo a quien administra Zentora.</li>
          <li>Si te acepta, recibes un usuario y una contraseña.</li>
          <li>Entra con ellos. No hay registro público.</li>
        </ol>
        <p>¿Olvidaste la contraseña? Pide una nueva a la misma persona.</p>
      </section>
    </main>
  );
}

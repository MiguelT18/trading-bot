"use client";

// La puerta de entrada: sin iniciar sesión no se ve Zentora (ni chat ni operaciones).
import { Eye, EyeOff, LoaderCircle } from "lucide-react";
import { createContext, useCallback, useContext, useEffect, useState, type FormEvent, type ReactNode } from "react";

import { enviar, leerSesion, SESION_TERMINADA, type Sesion, type Usuario } from "@/lib/cuenta";

const REINTENTO_MS = 3000;

type Cuenta = { usuario: Usuario; salir: () => void };
const Contexto = createContext<Cuenta | null>(null);
/** null solo fuera de la puerta de entrada. */
export const useCuenta = () => useContext(Contexto);

export default function Acceso({ children }: { children: ReactNode }) {
  const [sesion, setSesion] = useState<Sesion>();
  const [fallo, setFallo] = useState("");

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
    await comprobar();
  }

  if (!sesion) {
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
  return <Contexto.Provider value={{ usuario: sesion.usuario, salir }}>{children}</Contexto.Provider>;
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
    <main className="acceso">
      <form className="tarjeta" onSubmit={entrar}>
        <h1>Zentora</h1>
        <h2>Iniciar sesión</h2>
        {!activa && (
          <p className="error" role="alert">
            Nexa todavía no tiene las cuentas activas. Sigue «Cómo se configura» en docs/18-cuenta-y-perfil.md y reinicia
            la API.
          </p>
        )}
        <label htmlFor="usuario">Usuario</label>
        <input
          id="usuario"
          name="usuario"
          type="text"
          autoComplete="username"
          autoCapitalize="none"
          autoCorrect="off"
          spellCheck={false}
          maxLength={60}
          enterKeyHint="next"
          required
        />
        <label htmlFor="contrasena">Contraseña</label>
        <div className="clave">
          <input
            id="contrasena"
            name="contrasena"
            type={ver ? "text" : "password"}
            autoComplete="current-password"
            autoCapitalize="none"
            spellCheck={false}
            maxLength={200}
            enterKeyHint="go"
            required
          />
          <button type="button" className="icono" aria-pressed={ver} aria-label="Mostrar la contraseña" onClick={() => setVer(!ver)}>
            {ver ? <EyeOff size={18} aria-hidden /> : <Eye size={18} aria-hidden />}
          </button>
        </div>
        <label className="recordar">
          <input type="checkbox" name="recordar" />
          Recordarme en este equipo durante 30 días
        </label>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <button type="submit" className="control principal" disabled={entrando || !activa}>
          {entrando ? "Entrando…" : "Entrar"}
        </button>
        <p className="suave">
          El acceso es por invitación. Si olvidaste tu contraseña, pídele otra a quien te lo dio.
        </p>
        <p className="suave">
          Zentora guarda tus preguntas a Nexa y las operaciones que apuntes para hacer tu perfil. Puedes borrarlo todo
          desde «Perfil».
        </p>
      </form>
    </main>
  );
}

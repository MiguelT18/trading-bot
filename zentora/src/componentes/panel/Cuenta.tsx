"use client";

// «Tu cuenta», desde el perfil: la foto, el nombre, el usuario con el que se entra y la contraseña.
import { Check, Eye, EyeOff, Pencil } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent, type InputHTMLAttributes } from "react";
import { Button, FileTrigger, ToggleButton, ToggleButtonGroup } from "react-aria-components";

import { useCuenta } from "@/componentes/Acceso";
import Avatar from "@/componentes/Avatar";
import { enviar, type Usuario } from "@/lib/cuenta";
import { preparar } from "@/lib/foto";

const CARAS = [
  { valor: "perfil", texto: "Perfil" },
  { valor: "usuario", texto: "Usuario" },
  { valor: "contrasena", texto: "Contraseña" },
] as const;
type Cara = (typeof CARAS)[number]["valor"];
type Aviso = { cara: Cara; texto: string; mal: boolean };

export default function BotonCuenta() {
  const cuenta = useCuenta();
  const [abierta, setAbierta] = useState(false);
  if (!cuenta) return null;
  const { nombre, usuario } = cuenta.usuario;
  return (
    <>
      <button type="button" className="tu-cuenta" aria-haspopup="dialog" onClick={() => setAbierta(true)}>
        <Avatar nombre={nombre} foto={cuenta.foto} />
        <span>
          <strong>{nombre}</strong>
          <span className="suave">{usuario}</span>
        </span>
        <Pencil size={16} aria-hidden />
        <span className="solo-lectores">Editar tu cuenta</span>
      </button>
      {abierta && <Dialogo alCerrar={() => setAbierta(false)} />}
    </>
  );
}

function Dialogo({ alCerrar }: { alCerrar: () => void }) {
  const cuenta = useCuenta()!;
  const dialogo = useRef<HTMLDialogElement>(null);
  const [cara, setCara] = useState<Cara>("perfil");
  const [aviso, setAviso] = useState<Aviso>();
  const [mandando, setMandando] = useState(false);
  const { nombre, usuario } = cuenta.usuario;

  useEffect(() => dialogo.current!.showModal(), []);
  const cerrar = () => {
    dialogo.current!.close(); // Antes de desmontarlo: así el foco vuelve al botón.
    alCerrar();
  };

  /** Manda un cambio y dice cómo fue, dentro de la cara desde la que se pidió. */
  async function mandar(hacer: () => Promise<string>) {
    setMandando(true);
    setAviso(undefined);
    try {
      setAviso({ cara, texto: await hacer(), mal: false });
    } catch (fallo) {
      setAviso({ cara, texto: (fallo as Error).message, mal: true });
    } finally {
      setMandando(false);
    }
  }

  function alEnviar(hacer: (datos: FormData, formulario: HTMLFormElement) => Promise<string>) {
    return (evento: FormEvent<HTMLFormElement>) => {
      evento.preventDefault();
      const formulario = evento.currentTarget;
      void mandar(() => hacer(new FormData(formulario), formulario));
    };
  }

  async function cambiarFoto(foto: string | null) {
    await enviar("/api/cuenta/foto", { foto });
    cuenta.ponerFoto(foto);
    return foto ? "Foto guardada." : "Foto quitada.";
  }

  const mensaje = (de: Cara) => (
    <p className={aviso?.mal ? "aviso-cuenta error" : "aviso-cuenta"} role={aviso?.mal ? "alert" : "status"}>
      {aviso?.cara === de && (
        <>
          {!aviso.mal && <Check size={16} aria-hidden />} {aviso.texto}
        </>
      )}
    </p>
  );

  // Las tres caras ocupan el mismo sitio: el diálogo mide siempre lo de la más alta y no salta al cambiar.
  const enCara = (de: Cara) => ({ inert: cara !== de, "data-oculta": cara !== de || undefined });

  return (
    <dialog
      ref={dialogo}
      className="dialogo cuenta-dialogo"
      aria-labelledby="cuenta-titulo"
      onCancel={(e) => {
        e.preventDefault();
        cerrar();
      }}
    >
      <h2 id="cuenta-titulo">Tu cuenta</h2>
      <ToggleButtonGroup
        className="segmentos"
        aria-label="Qué cambiar"
        selectionMode="single"
        disallowEmptySelection
        selectedKeys={[cara]}
        onSelectionChange={(claves) => setCara([...claves][0] as Cara)}
      >
        {CARAS.map((c) => (
          <ToggleButton key={c.valor} id={c.valor}>
            {c.texto}
          </ToggleButton>
        ))}
      </ToggleButtonGroup>

      <div className="caras">
        <form
          {...enCara("perfil")}
          onSubmit={alEnviar(async (datos) => {
            const nuevo = await enviar<Usuario>("/api/cuenta/nombre", { nombre: datos.get("nombre") });
            cuenta.actualizar(nuevo);
            return "Nombre guardado.";
          })}
        >
          <div className="foto">
            <Avatar nombre={nombre} foto={cuenta.foto} />
            <FileTrigger
              acceptedFileTypes={["image/jpeg", "image/png", "image/webp"]}
              onSelect={(archivos) => {
                const archivo = archivos?.[0];
                if (archivo) void mandar(async () => cambiarFoto(await preparar(archivo)));
              }}
            >
              <Button className="control" isDisabled={mandando}>
                {cuenta.foto ? "Cambiar foto" : "Poner foto"}
              </Button>
            </FileTrigger>
            {cuenta.foto && (
              <Button className="discreto" isDisabled={mandando} onPress={() => void mandar(() => cambiarFoto(null))}>
                Quitar
              </Button>
            )}
          </div>
          <Campo etiqueta="Nombre" name="nombre" defaultValue={nombre} maxLength={60} autoComplete="name" />
          {mensaje("perfil")}
          <button type="submit" className="control principal" disabled={mandando}>
            Guardar nombre
          </button>
        </form>

        <form
          {...enCara("usuario")}
          onSubmit={alEnviar(async (datos, formulario) => {
            const nuevo = await enviar<Usuario>("/api/cuenta/usuario", {
              usuario: datos.get("usuario"),
              contrasena: datos.get("contrasena"),
            });
            cuenta.actualizar(nuevo);
            formulario.querySelector<HTMLInputElement>("[name=contrasena]")!.value = "";
            return `Listo. Desde ahora entras con «${nuevo.usuario}».`;
          })}
        >
          <Campo
            etiqueta="Usuario para entrar"
            ayuda="De 3 a 30: letras sin tilde, números, punto o guion."
            name="usuario"
            defaultValue={usuario}
            minLength={3}
            maxLength={30}
            pattern="[A-Za-z0-9._\-]+"
            autoComplete="username"
            autoCapitalize="none"
            autoCorrect="off"
            spellCheck={false}
          />
          <Campo etiqueta="Tu contraseña" name="contrasena" type="password" autoComplete="current-password" />
          {mensaje("usuario")}
          <button type="submit" className="control principal" disabled={mandando}>
            Cambiar usuario
          </button>
        </form>

        <form
          {...enCara("contrasena")}
          onSubmit={alEnviar(async (datos, formulario) => {
            await enviar("/api/cuenta/contrasena", { actual: datos.get("actual"), nueva: datos.get("nueva") });
            formulario.reset();
            return "Contraseña cambiada.";
          })}
        >
          {/* Para que el gestor de contraseñas sepa de qué usuario es. */}
          <input type="text" name="username" autoComplete="username" value={usuario} readOnly hidden />
          <Campo etiqueta="Contraseña actual" name="actual" type="password" autoComplete="current-password" />
          <Campo
            etiqueta="Contraseña nueva"
            ayuda="De 8 a 72 caracteres."
            name="nueva"
            type="password"
            autoComplete="new-password"
            minLength={8}
            maxLength={72}
          />
          {mensaje("contrasena")}
          <button type="submit" className="control principal" disabled={mandando}>
            Cambiar contraseña
          </button>
        </form>
      </div>

      <div className="botones">
        <Button className="control" onPress={cerrar}>
          Cerrar
        </Button>
      </div>
    </dialog>
  );
}

function Campo({ etiqueta, ayuda, type = "text", ...resto }: { etiqueta: string; ayuda?: string } & InputHTMLAttributes<HTMLInputElement>) {
  const [ver, setVer] = useState(false);
  const clave = type === "password";
  return (
    <div className="dato">
      <label htmlFor={`cuenta-${resto.name}`}>{etiqueta}</label>
      {ayuda && (
        <span id={`cuenta-${resto.name}-ayuda`} className="suave">
          {ayuda}
        </span>
      )}
      <span className="hueco-dato">
        <input
          {...resto}
          id={`cuenta-${resto.name}`}
          type={clave && ver ? "text" : type}
          aria-describedby={ayuda ? `cuenta-${resto.name}-ayuda` : undefined}
          required
        />
        {clave && (
          <button type="button" className="ojo" aria-pressed={ver} aria-label={`Mostrar: ${etiqueta}`} onClick={() => setVer(!ver)}>
            {ver ? <EyeOff size={18} aria-hidden /> : <Eye size={18} aria-hidden />}
          </button>
        )}
      </span>
    </div>
  );
}

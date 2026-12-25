"use client";

import { CircleAlert, LoaderCircle, WifiOff } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { Button, I18nProvider } from "react-aria-components";

import { crearCapa, type Arrastre, type Capa } from "@/capa/grafico";
import { useCuenta } from "@/componentes/Acceso";
import Ajustes, { AUTOMATICO } from "@/componentes/Ajustes";
import Apuntar from "@/componentes/Apuntar";
import BotonAspecto from "@/componentes/Aspecto";
import { useAnalisis } from "@/componentes/Analisis";
import Barridas from "@/componentes/Barridas";
import Chat from "@/componentes/Chat";
import { BarraDibujo, BotonDibujar, useDibujos } from "@/componentes/Dibujar";
import { Ganas, Pierdes } from "@/componentes/Cifras";
import ConfirmarQuitar, { Quitada } from "@/componentes/Quitar";
import Eventos, { useEventos } from "@/componentes/Eventos";
import FichaRiesgo from "@/componentes/FichaRiesgo";
import Logo from "@/componentes/Logo";
import MenuCuenta from "@/componentes/MenuCuenta";
import Noticias from "@/componentes/Noticias";
import Panel, { type Pestana } from "@/componentes/Panel";
import SelectorMercado from "@/componentes/SelectorMercado";
import Temporalidad from "@/componentes/Temporalidad";
import { esAspecto, type Aspecto } from "@/lib/aspectos";
import { pedir, type Operacion, type Opciones, type Seleccion, type Vela } from "@/lib/api";
import { useAmplia, useConectado } from "@/lib/disposicion";
import { cuando } from "@/lib/eventos";
import { operacionDe, type Plan } from "@/lib/planes";
import { useFicha } from "@/lib/ficha";
import { SESION_TERMINADA } from "@/lib/cuenta";
import { siNo, useGuardado } from "@/lib/guardado";
import { describirOperacion } from "@/lib/formato";
import { colorDelNavegador, useTema } from "@/lib/tema";
import { consulta, guardar, juntar, leer, type RespuestaVelas } from "@/lib/velas";

const REFRESCO_MS = 1000; // Solo llegan las velas nuevas o cambiadas.
const REINTENTO_MS = 5000;

type Estado = { tipo: "carga" | "vivo" | "vacio" | "error"; texto: string };
const CARGANDO: Estado = { tipo: "carga", texto: "Cargando velas…" };

export default function Grafico() {
  const contenedor = useRef<HTMLElement>(null);
  const capa = useRef<Capa>(null);
  const [opciones, setOpciones] = useState<Opciones>();
  const [seleccion, setSeleccion] = useState<Seleccion>();
  const [estado, setEstado] = useState<Estado>(CARGANDO);
  const [hayVelas, setHayVelas] = useState(false);
  const [operacion, setOperacion] = useState<Operacion>();
  const [preguntando, setPreguntando] = useState(false); // El diálogo de quitar está abierto.
  const [quitada, setQuitada] = useState<Operacion>(); // Lo que aún se puede recuperar.
  const [retirada, setRetirada] = useState(false); // Se acaba de quitar: el foco va a «Preparar».
  const [confirmar, setConfirmar] = useGuardado("zentora-confirmar", true, siNo);
  const [pestana, setPestana] = useGuardado<Pestana>("zentora-pestana", "ficha", (p) =>
    ["ficha", "chat", "ajustes"].includes(p as string),
  );
  const [aspecto, setAspecto] = useGuardado<Aspecto>("zentora-aspecto", "velas", esAspecto);
  const [modelo, setModelo] = useState(AUTOMATICO);
  const [arrastre, setArrastre] = useState<Arrastre>();
  const [moviendo, setMoviendo] = useState(false); // Al arrastrar el gráfico, los controles se apartan.
  const mercado = opciones?.mercados.find((m) => m.nombre === seleccion?.mercado);
  const decimales = useRef(2); // Para las líneas, que se crean una sola vez.
  const amplia = useAmplia();
  const cuenta = useCuenta();
  const conectado = useConectado();
  const tema = useTema();
  const [pedida, setPedida] = useState<{ clave: Pestana }>(); // El panel que se abre desde el menú de la cuenta.
  const router = useRouter();
  const ficha = useFicha(seleccion?.mercado ?? "", operacion);
  const todos = useEventos();
  const eventos = mercado?.grupo ? [] : todos; // A los sintéticos no los mueven las noticias.

  useEffect(() => {
    const nueva = crearCapa(
      contenedor.current!,
      (campo, precio) => setOperacion((antes) => antes && { ...antes, [campo]: precio.toFixed(decimales.current) }),
      setArrastre,
    );
    capa.current = nueva;
    return () => {
      capa.current = null;
      nueva.quitar();
    };
  }, []);

  const analisis = useAnalisis(seleccion, capa); // Después del efecto que crea la capa.

  useEffect(() => {
    capa.current?.repintar();
    colorDelNavegador(tema);
  }, [tema]);

  const dibujos = useDibujos(seleccion?.mercado, capa);

  useEffect(() => capa.current?.ponerAspecto(aspecto), [aspecto]);

  // Las opciones se piden hasta que el servicio de Python esté arriba.
  useEffect(() => {
    let espera: ReturnType<typeof setTimeout>;
    const control = new AbortController();
    const cargar = async () => {
      try {
        const nuevas = await pedir<Opciones>("/api/opciones", control.signal);
        const [antes, marco] = JSON.parse(localStorage.getItem("zentora") ?? "[]");
        const nombres = nuevas.mercados.map((m) => m.nombre);
        setOpciones(nuevas);
        const guardado = localStorage.getItem("zentora-modelo") ?? AUTOMATICO;
        setModelo(nuevas.modelos_chat?.includes(guardado) ? guardado : AUTOMATICO); // Solo los de config.yaml.
        setSeleccion({
          mercado: nombres.includes(antes) ? antes : nombres[0],
          temporalidad: nuevas.temporalidades.includes(marco) ? marco : "15m",
        });
      } catch (error) {
        if (control.signal.aborted) return;
        setEstado({ tipo: "error", texto: `${(error as Error).message} Reintentando…` });
        espera = setTimeout(cargar, REINTENTO_MS);
      }
    };
    cargar();
    return () => {
      control.abort();
      clearTimeout(espera);
    };
  }, []);

  useEffect(() => {
    if (!seleccion) return;
    let espera: ReturnType<typeof setTimeout>;
    let pintadas: Vela[] | undefined;
    let precargado = false;
    const control = new AbortController(); // Al cambiar de selección se descarta lo anterior.

    const pintar = (velas: Vela[], entera: boolean) => {
      if (velas.length === 0 || !capa.current) return;
      if (!pintadas || entera) {
        capa.current.ponerVelas(velas);
        setHayVelas(true);
      } else {
        // Solo lo cambiado: así no se pierde el zoom ni el desplazamiento del usuario.
        const ultima = pintadas.at(-1)!.time;
        const anterior = pintadas.at(-2);
        for (const vela of velas) {
          if (vela.time >= ultima) capa.current.actualizarVela(vela);
          else if (anterior && vela.time === anterior.time && vela.close !== anterior.close) {
            capa.current.actualizarVela(vela, true); // La oficial, al cerrar.
          }
        }
      }
      pintadas = velas;
    };

    capa.current?.ponerVelas([]);
    setHayVelas(false);
    const guardadas = leer(seleccion);
    if (guardadas) {
      pintar(guardadas, true); // Al momento; «En vivo» solo cuando Nexa lo confirme.
      setEstado({ tipo: "carga", texto: "Actualizando…" });
    } else {
      setEstado(CARGANDO);
    }
    try {
      localStorage.setItem("zentora", JSON.stringify([seleccion.mercado, seleccion.temporalidad]));
    } catch {
      // Almacén lleno o bloqueado: solo no se recuerda el mercado.
    }

    // Las demás temporalidades, por detrás, para que cambiar sea inmediato.
    const precargar = () => {
      for (const temporalidad of opciones?.temporalidades ?? []) {
        const otra = { mercado: seleccion.mercado, temporalidad };
        if (temporalidad === seleccion.temporalidad || leer(otra)) continue;
        pedir<RespuestaVelas>(`/api/velas?${consulta(otra, undefined)}&precarga=1`, control.signal)
          .then(({ velas }) => guardar(otra, velas))
          .catch(() => {}); // Se pedirá al elegirla.
      }
    };

    const actualizar = async () => {
      try {
        const antes = leer(seleccion);
        const respuesta = await pedir<RespuestaVelas>(`/api/velas?${consulta(seleccion, antes)}`, control.signal);
        if (control.signal.aborted || !capa.current) return;
        const velas = juntar(antes, respuesta);
        guardar(seleccion, velas);
        pintar(velas, !respuesta.parcial);
        const hora = new Date().toLocaleTimeString("es", { timeZone: "UTC", hour: "2-digit", minute: "2-digit" });
        setEstado(
          velas.length > 0
            ? { tipo: "vivo", texto: `En vivo · ${hora} UTC` }
            : { tipo: "vacio", texto: "No hay velas de este mercado en esta temporalidad. Prueba con otra." },
        );
        if (!precargado) {
          precargado = true;
          precargar();
        }
        espera = setTimeout(actualizar, REFRESCO_MS);
      } catch (error) {
        if (control.signal.aborted) return;
        setEstado({ tipo: "error", texto: `${(error as Error).message} Reintentando…` });
        espera = setTimeout(actualizar, REINTENTO_MS);
      }
    };
    actualizar();
    return () => {
      control.abort();
      clearTimeout(espera);
    };
  }, [seleccion]);

  useEffect(() => {
    if (!mercado) return;
    decimales.current = mercado.decimales;
    capa.current?.formato(mercado.decimales);
  }, [mercado]);

  useEffect(() => {
    capa.current?.lineas.pintar(
      operacion && {
        entrada: Number(operacion.entrada),
        stop: Number(operacion.stop),
        objetivo: Number(operacion.objetivo),
      },
    );
  }, [operacion]);

  // Los precios de un mercado no sirven en otro.
  useEffect(() => {
    setOperacion(undefined);
    setQuitada(undefined);
    setRetirada(false);
    setPreguntando(false);
  }, [seleccion?.mercado]);

  // Sin confirmación, lo quitado se puede recuperar unos segundos.
  function quitar(preguntar: boolean) {
    if (preguntar) return setPreguntando(true);
    setQuitada(operacion);
    setRetirada(true);
    setOperacion(undefined);
  }

  const puedeColocar = hayVelas && estado.tipo === "vivo";

  // Punto de partida: compra al último precio, con el stop a dos velas típicas y el objetivo al doble.
  function colocar() {
    dispatchEvent(new Event(SESION_TERMINADA)); // Si la sesión ya no vale, se vuelve a la entrada.
    const velas = (capa.current?.velas() ?? []).slice(-50);
    const ultima = velas.at(-1);
    if (!ultima || !mercado || !puedeColocar) return; // Nunca con un precio sin confirmar.
    const rangos = velas.map((v) => v.high - v.low).sort((a, b) => a - b);
    const distancia = 2 * rangos[Math.floor(rangos.length / 2)];
    const precio = (valor: number) => valor.toFixed(mercado.decimales);
    setQuitada(undefined);
    setRetirada(false);
    setOperacion({
      entrada: precio(ultima.close),
      stop: precio(ultima.close - distancia),
      objetivo: precio(ultima.close + 2 * distancia),
      lote: String(mercado.lote_minimo),
      saldo: "",
      riesgo: "",
    });
  }

  // Un plan de Nexa pasa a la ficha, que calcula el lote y el riesgo como en cualquier operación.
  function ponerPlan(plan: Plan) {
    if (!mercado) return;
    setQuitada(undefined);
    setRetirada(false);
    setOperacion((antes) => operacionDe(plan, mercado.decimales, mercado.lote_minimo, antes?.saldo ?? ""));
    setPestana("ficha");
    setPedida({ clave: "ficha" });
  }

  function mover() {
    const fin = () => {
      setMoviendo(false);
      removeEventListener("pointermove", seguir);
      removeEventListener("pointerup", fin);
      removeEventListener("pointercancel", fin);
    };
    const seguir = () => setMoviendo(true);
    addEventListener("pointermove", seguir, { once: true });
    addEventListener("pointerup", fin);
    addEventListener("pointercancel", fin);
  }

  // El perfil tiene su página; los ajustes, su pestaña del panel.
  const abrirDeLaCuenta = (clave: "perfil" | "ajustes") => {
    if (clave === "perfil") return router.push("/perfil");
    setPestana(clave);
    setPedida({ clave });
  };

  const elegir = (clave: keyof Seleccion) => (valor: string) =>
    setSeleccion((antes) => antes && { ...antes, [clave]: valor });
  // La que pide Nexa: con la misma no se toca nada, para no volver a cargar las velas.
  const ponerTemporalidad = (temporalidad: string) =>
    setSeleccion((antes) => (antes && antes.temporalidad !== temporalidad ? { ...antes, temporalidad } : antes));
  const aviso = !conectado
    ? { icono: <WifiOff size={16} aria-hidden />, texto: "Sin conexión. Se muestran los últimos datos recibidos." }
    : estado.tipo === "error" && hayVelas
      ? { icono: <CircleAlert size={16} aria-hidden />, texto: estado.texto }
      : undefined;

  return (
    <I18nProvider locale="es-ES">
      <div className="pantalla" data-moviendo={moviendo || undefined}>
        {/* Amplia, en mosaico: la barra del usuario arriba; debajo, el gráfico con sus controles y el panel al lado. */}
        {amplia && (
          <header className="barra-usuario">
            <h1>
              <Logo />
            </h1>
            <span className="hueco" />
            <p className="vivo" data-tipo={estado.tipo}>
              {estado.tipo === "vivo" ? estado.texto : ""}
            </p>
            <MenuCuenta alAbrir={abrirDeLaCuenta} />
          </header>
        )}
        <div className="lienzo">
          <p className="tendencia">
            {/* Lo primero que se lee: de qué activo y en qué temporalidad es el gráfico. */}
            <span className="activo">
              {seleccion && (
                <>
                  <strong>{seleccion.mercado}</strong> {seleccion.temporalidad}
                </>
              )}
            </span>
            <span>{analisis.tendencia}</span>
            {eventos[0] && (
              <span className="proximo">
                {eventos[0].nombre}: {cuando(eventos[0].hora, Date.now())}
              </span>
            )}
            <span className="suave">Describe lo ocurrido, no predice.</span>
          </p>
          <div className="grafico">
            <main ref={contenedor} aria-label="Gráfico de velas. Horas en UTC." onPointerDown={mover} />
            <Barridas
              capa={capa}
              barridas={analisis.barridas}
              decimales={mercado?.decimales ?? 2}
            />
            <BarraDibujo dibujos={dibujos} decimales={mercado?.decimales ?? 2} />
            {aviso && (
              <p className="aviso" role="alert">
                {aviso.icono}
                {aviso.texto}
              </p>
            )}
            {!hayVelas && conectado && (
              <div className="estado" role="status">
                {estado.tipo === "carga" ? (
                  <LoaderCircle className="girando" size={24} aria-hidden />
                ) : (
                  <CircleAlert size={24} aria-hidden />
                )}
                <p>{estado.texto}</p>
              </div>
            )}
          </div>
          <p className="pie">Horas en UTC. Nexa no predice entradas. Zentora no opera.</p>
        </div>

        {/* Debajo del gráfico (E7.34): a mano del pulgar en el móvil y con los menús hacia arriba. */}
        <div className="barra" role="group" aria-label="Controles del gráfico">
          {!amplia && (
            <h1>
              <Logo />
            </h1>
          )}
          <SelectorMercado valor={seleccion?.mercado} mercados={opciones?.mercados} alElegir={elegir("mercado")} />
          <Temporalidad valor={seleccion?.temporalidad} opciones={opciones?.temporalidades} alElegir={elegir("temporalidad")} />
          <span className="hueco" />
          <BotonAspecto valor={aspecto} alElegir={setAspecto} />
          <BotonDibujar dibujos={dibujos} decimales={mercado?.decimales ?? 2} />
        </div>

        <Panel
          pedida={pedida}
          pestana={pestana}
          alElegir={setPestana}
          resumen={
            !operacion ? (
              <Button className="control principal colocar" onPress={colocar} isDisabled={!puedeColocar}>
                Preparar operación
              </Button>
            ) : ficha.ficha ? (
              <>
                <div className="par">
                  <Pierdes ficha={ficha.ficha} />
                  <Ganas ficha={ficha.ficha} />
                </div>
                <p className="pista">Arrastra Stop y Objetivo en el gráfico.</p>
              </>
            ) : (
              <p className="suave">{ficha.error || "Calculando el riesgo…"}</p>
            )
          }
          paneles={{
            ficha: (
              <>
              <FichaRiesgo
                operacion={operacion}
                estado={ficha}
                decimales={mercado?.decimales ?? 2}
                alCambiar={setOperacion}
                alColocar={colocar}
                puedeColocar={puedeColocar}
                alQuitar={() => quitar(confirmar)}
                recienQuitada={retirada}
              />
              {cuenta && operacion && seleccion && ficha.ficha && !ficha.error && (
                <Apuntar operacion={operacion} seleccion={seleccion} />
              )}
              <Eventos eventos={eventos} />
              {mercado && !mercado.grupo && <Noticias mercado={mercado.nombre} />}
              </>
            ),
            chat: <Chat seleccion={seleccion} operacion={operacion} modelo={modelo} capa={capa} trazosPropios={dibujos.trazos} alCopiar={dibujos.copiar} alPonerPlan={ponerPlan} alCambiarMercado={elegir("mercado")} temporalidades={opciones?.temporalidades ?? []} alCambiarTemporalidad={ponerTemporalidad} alLimpiar={() => dibujos.cambiar({ accion: "borrarTodos" })} alRestaurar={() => dibujos.cambiar({ accion: "deshacer" })} decimales={mercado?.decimales ?? 2} />,
            ajustes: (
              <Ajustes
                modelos={opciones?.modelos_chat ?? []}
                modelo={modelo}
                confirmar={confirmar}
                alConfirmar={setConfirmar}
                capas={analisis.capas}
                setCapas={analisis.setCapas}
                alElegir={(nuevo) => {
                  setModelo(nuevo);
                  localStorage.setItem("zentora-modelo", nuevo);
                }}
              />
            ),
          }}
        />

        {preguntando && operacion && seleccion && mercado && (
          <ConfirmarQuitar
            descripcion={describirOperacion(operacion, seleccion.mercado, mercado.decimales)}
            alCancelar={() => setPreguntando(false)}
            alQuitar={(noPreguntar) => {
              setPreguntando(false);
              if (noPreguntar) setConfirmar(false);
              setOperacion(undefined);
              setRetirada(true);
              setQuitada(noPreguntar ? operacion : undefined);
            }}
          />
        )}
        <div className="region-quitada" role="status">
          {quitada && !operacion && (
            <Quitada
              alDeshacer={() => {
                setOperacion(quitada);
                setQuitada(undefined);
              }}
              alCaducar={() => setQuitada(undefined)}
            />
          )}
        </div>

        {arrastre && (
          <div
            className="lectura"
            data-bajo={arrastre.y < 120 || undefined}
            data-dedo={arrastre.dedo || undefined}
            style={{ left: Math.min(innerWidth - 110, Math.max(110, arrastre.x)), top: arrastre.y }}
          >
            {!ficha.ficha ? (
              <p className="suave">{ficha.error || "Calculando…"}</p>
            ) : (
              <>
                {arrastre.campo !== "objetivo" && <Pierdes ficha={ficha.ficha} />}
                {arrastre.campo !== "stop" && <Ganas ficha={ficha.ficha} />}
              </>
            )}
          </div>
        )}
      </div>
    </I18nProvider>
  );
}

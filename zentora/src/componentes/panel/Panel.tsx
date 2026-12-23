"use client";

// El panel del perfil: carga lo guardado y lo presenta en cifras, gráficos, calendario y lista.
import { ArrowLeft, LogOut } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Button } from "react-aria-components";

import { useCuenta } from "@/componentes/Acceso";
import Calendario from "@/componentes/panel/Calendario";
import { Cifra, Seccion } from "@/componentes/panel/Cifra";
import { Acumulado, PorDia, PorMercado } from "@/componentes/panel/Graficos";
import Habitos from "@/componentes/panel/Habitos";
import Operaciones from "@/componentes/panel/Operaciones";
import { pedir } from "@/lib/api";
import { enviar, resultado, SESION_TERMINADA, type Guardada, type Perfil as Resumen } from "@/lib/cuenta";
import { agrupar, cerradas, delPeriodo, PERIODOS, resumir, type Periodo } from "@/lib/estadisticas";
import { usd } from "@/lib/formato";

const numero = (v: number | null, texto: (n: number) => string) => (v === null ? "—" : texto(v));
const corto = (v: number) => v.toLocaleString("es-ES", { maximumFractionDigits: 2 });
const tono = (v: number) => (v > 0 ? "sube" : v < 0 ? "baja" : undefined);

export default function Panel() {
  const cuenta = useCuenta();
  const [habitos, setHabitos] = useState<Resumen>();
  const [operaciones, setOperaciones] = useState<Guardada[]>();
  const [periodo, setPeriodo] = useState<Periodo>("todo");
  const [error, setError] = useState("");

  const cargar = useCallback(async () => {
    try {
      const [nuevo, guardadas] = await Promise.all([
        pedir<Resumen>("/api/perfil"),
        pedir<{ operaciones: Guardada[] }>("/api/operaciones"),
      ]);
      setHabitos(nuevo);
      setOperaciones(guardadas.operaciones);
      setError("");
    } catch (fallo) {
      setError((fallo as Error).message);
      dispatchEvent(new Event(SESION_TERMINADA)); // Si fue la sesión, se vuelve a la entrada.
    }
  }, []);

  useEffect(() => void cargar(), [cargar]);

  if (!cuenta) return null;

  async function mandar(ruta: string, cuerpo: unknown) {
    try {
      await enviar(ruta, cuerpo);
      await cargar();
    } catch (fallo) {
      setError((fallo as Error).message);
    }
  }

  const todas = cerradas(operaciones ?? []);
  const lista = delPeriodo(todas, periodo);
  const r = resumir(lista);

  return (
    <main className="tablero-perfil">
      <div className="mx-auto grid max-w-6xl gap-4 p-4 pb-12">
        <header className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <Link href="/" className="control text-foreground no-underline">
              <ArrowLeft size={16} aria-hidden /> Gráfico
            </Link>
            <h1 className="text-xl font-semibold">{cuenta.usuario.nombre}</h1>
          </div>
          <Button className="discreto" onPress={cuenta.salir}>
            <LogOut size={16} aria-hidden /> Cerrar sesión
          </Button>
        </header>

        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}

        {!operaciones ? (
          !error && <p className="suave">Cargando tu perfil…</p>
        ) : (
          <>
            <div className="flex gap-1" role="group" aria-label="Periodo">
              {PERIODOS.map((p) => (
                <button
                  key={p.valor}
                  type="button"
                  aria-pressed={periodo === p.valor}
                  onClick={() => setPeriodo(p.valor)}
                  className={periodo === p.valor ? "control principal" : "control"}
                >
                  {p.texto}
                </button>
              ))}
            </div>

            {habitos?.aviso && <p className="suave">{habitos.aviso}</p>}

            <dl className="grid grid-cols-2 gap-3 md:grid-cols-4">
              <Cifra nombre="Resultado total" valor={resultado(r.total_r)} tono={tono(r.total_r)} nota={`${usd(r.total_usd)} estimados`} />
              <Cifra
                nombre="En ganancia"
                valor={numero(r.aciertos_pct, (v) => `${Math.round(v)} %`)}
                nota={`${r.operaciones} ${r.operaciones === 1 ? "operación cerrada" : "operaciones cerradas"}`}
              />
              <Cifra
                nombre="Días en ganancia"
                valor={`${r.dias_verdes}`}
                nota={`${r.dias_rojos} en pérdida de ${r.dias.length} operados`}
              />
              <Cifra
                nombre="Ganado por cada 1 perdido"
                valor={numero(r.factor, corto)}
                nota={r.factor === null ? "Falta alguna pérdida para calcularlo" : "Más de 1 es ganar en conjunto"}
              />
              <Cifra
                nombre="Resultado medio"
                valor={numero(r.media_r, resultado)}
                nota={`Gana ${numero(r.ganancia_media_r, corto)} R · pierde ${numero(r.perdida_media_r, corto)} R`}
              />
              <Cifra nombre="Peor caída" valor={`${corto(r.caida_r)} R`} nota="Desde el punto más alto" />
              <Cifra
                nombre="Mejor día"
                valor={r.mejor_dia ? resultado(r.mejor_dia.r) : "—"}
                tono={r.mejor_dia ? "sube" : undefined}
                nota={r.mejor_dia ? fecha(r.mejor_dia.nombre) : "Aún ninguno en ganancia"}
              />
              <Cifra
                nombre="Peor día"
                valor={r.peor_dia ? resultado(r.peor_dia.r) : "—"}
                tono={r.peor_dia ? "baja" : undefined}
                nota={r.peor_dia ? fecha(r.peor_dia.nombre) : "Aún ninguno en pérdida"}
              />
            </dl>

            {r.operaciones === 0 ? (
              <Seccion titulo="Sin operaciones cerradas en este periodo">
                <p className="suave">
                  Coloca una operación en el gráfico, pulsa «Apuntar en mi registro» y anota aquí su salida.
                </p>
              </Seccion>
            ) : (
              <>
                <div className="grid gap-4 lg:grid-cols-2">
                  <Seccion titulo="Rendimiento acumulado" nota="Suma de R, operación a operación">
                    <Acumulado curva={r.curva} />
                  </Seccion>
                  <Seccion titulo="Resultado por día" nota="Por encima de cero, día en ganancia">
                    <PorDia dias={r.dias} />
                  </Seccion>
                </div>
                <div className="grid gap-4 lg:grid-cols-2">
                  <Calendario dias={r.dias} />
                  <Seccion titulo="Por mercado" nota="Suma de R de cada uno">
                    <PorMercado grupos={agrupar(lista, (o) => o.mercado)} />
                  </Seccion>
                </div>
              </>
            )}

            {habitos && <Habitos habitos={habitos} />}

            <Operaciones operaciones={operaciones} alMandar={mandar} />

            <p className="suave">
              R es las veces que ganaste o perdiste lo que arriesgabas. Los dólares son R por la pérdida prevista de
              cada operación; no salen de tu cuenta del bróker ni descuentan lo que te haya cobrado. El panel describe
              lo que hiciste: no predice ni recomienda.
            </p>
          </>
        )}
      </div>
    </main>
  );
}

const fecha = (dia: string) =>
  new Date(`${dia}T12:00:00`).toLocaleDateString("es-ES", { day: "numeric", month: "short", year: "numeric" });

"use client";

// El panel del perfil: carga lo guardado y lo presenta en cifras, gráficos, calendario y lista.
import { ArrowLeft, LogOut } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Button, ToggleButton, ToggleButtonGroup } from "react-aria-components";

import { Card } from "@/components/ui/card";
import { useCuenta } from "@/componentes/Acceso";
import Calendario from "@/componentes/panel/Calendario";
import BotonCuenta from "@/componentes/panel/Cuenta";
import { Cifra, Seccion } from "@/componentes/panel/Cifra";
import { Acumulado, PorDia, PorMercado } from "@/componentes/panel/Graficos";
import Esqueleto from "@/componentes/panel/Esqueleto";
import Habitos from "@/componentes/panel/Habitos";
import Operaciones from "@/componentes/panel/Operaciones";
import { HUECO, REJILLA } from "@/componentes/panel/rejilla";
import { pedir } from "@/lib/api";
import { enviar, resultado, SESION_TERMINADA, type Guardada, type Perfil as Resumen } from "@/lib/cuenta";
import { agrupar, cerradas, delPeriodo, PERIODOS, resumir, type Periodo } from "@/lib/estadisticas";
import { usd } from "@/lib/formato";
import { cn } from "@/lib/utils";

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
        <header className="flex flex-wrap items-center gap-3">
          <Link href="/app" className="control text-foreground no-underline">
            <ArrowLeft size={16} aria-hidden /> Gráfico
          </Link>
          <h1 className="solo-lectores">Tu perfil</h1>
          <BotonCuenta />
          <ToggleButtonGroup
            className="segmentos"
            aria-label="Periodo"
            selectionMode="single"
            disallowEmptySelection
            selectedKeys={[periodo]}
            onSelectionChange={(claves) => setPeriodo([...claves][0] as Periodo)}
          >
            {PERIODOS.map((p) => (
              <ToggleButton key={p.valor} id={p.valor}>
                {p.texto}
              </ToggleButton>
            ))}
          </ToggleButtonGroup>
          <Button className="discreto" onPress={cuenta.salir}>
            <LogOut size={16} aria-hidden /> Cerrar sesión
          </Button>
        </header>

        {error && (
          <p className="error" role="alert">
            {error}{" "}
            <button type="button" className="control" onClick={() => void cargar()}>
              Reintentar
            </button>
          </p>
        )}

        {!operaciones ? (
          !error && <Esqueleto />
        ) : (
          <>
            {habitos?.aviso && <p className="suave">{habitos.aviso}</p>}

            <div className={REJILLA}>
              {r.operaciones === 0 ? (
                <Seccion titulo="Sin operaciones cerradas en este periodo" className={HUECO.ancho}>
                  <p className="suave">
                    Coloca una operación en el gráfico, pulsa «Apuntar en mi registro» y anota aquí su salida.
                  </p>
                </Seccion>
              ) : (
                <>
                  <Card className={cn("min-w-0 gap-3 border-0 p-5 shadow-none", HUECO.principal)}>
                    <div>
                      <h2 className="text-sm text-muted-foreground">Resultado total</h2>
                      <p className={cn("text-5xl font-semibold tabular-nums", tono(r.total_r) === "sube" && "text-sube", tono(r.total_r) === "baja" && "text-baja")}>
                        {resultado(r.total_r)}
                      </p>
                      <p className="text-sm text-muted-foreground">{usd(r.total_usd)} estimados · suma de R, operación a operación</p>
                    </div>
                    <Acumulado curva={r.curva} />
                  </Card>
                  <Cifra
                    className={HUECO.lado}
                    nombre="En ganancia"
                    valor={numero(r.aciertos_pct, (v) => `${Math.round(v)} %`)}
                    nota={`${r.operaciones} ${r.operaciones === 1 ? "operación cerrada" : "operaciones cerradas"}`}
                  >
                    <div className="h-2 overflow-hidden rounded-full bg-muted" aria-hidden>
                      <div className="h-full rounded-full bg-sube" style={{ width: `${r.aciertos_pct ?? 0}%` }} />
                    </div>
                  </Cifra>
                  <Cifra
                    className={HUECO.lado}
                    nombre="Ganado por cada 1 perdido"
                    valor={numero(r.factor, corto)}
                    nota={r.factor === null ? "Falta alguna pérdida para calcularlo" : "Más de 1 es ganar en conjunto"}
                  />
                  <Cifra
                    className={HUECO.tercio}
                    nombre="Resultado medio"
                    valor={numero(r.media_r, resultado)}
                    nota={`Gana ${numero(r.ganancia_media_r, corto)} R · pierde ${numero(r.perdida_media_r, corto)} R`}
                  />
                  <Cifra className={HUECO.tercio} nombre="Peor caída" valor={`${corto(r.caida_r)} R`} nota="Desde el punto más alto" />
                  <Cifra
                    className={cn(HUECO.tercio, "sm:col-span-2")}
                    nombre="Días en ganancia"
                    valor={`${r.dias_verdes} de ${r.dias.length}`}
                    nota={`${r.dias_rojos} en pérdida`}
                  >
                    <dl className="grid grid-cols-2 gap-2 text-sm">
                      <div>
                        <dt className="text-xs text-muted-foreground">Mejor{r.mejor_dia && `, ${fecha(r.mejor_dia.nombre)}`}</dt>
                        <dd className="font-semibold text-sube">{r.mejor_dia ? resultado(r.mejor_dia.r) : "—"}</dd>
                      </div>
                      <div>
                        <dt className="text-xs text-muted-foreground">Peor{r.peor_dia && `, ${fecha(r.peor_dia.nombre)}`}</dt>
                        <dd className="font-semibold text-baja">{r.peor_dia ? resultado(r.peor_dia.r) : "—"}</dd>
                      </div>
                    </dl>
                  </Cifra>
                  <Calendario dias={r.dias} className={HUECO.calendario} />
                  <Seccion titulo="Resultado por día" nota="Por encima de cero, día en ganancia" className={HUECO.grafico}>
                    <PorDia dias={r.dias} />
                  </Seccion>
                  <Seccion titulo="Por mercado" nota="Suma de R de cada uno" className={HUECO.grafico}>
                    <PorMercado grupos={agrupar(lista, (o) => o.mercado)} />
                  </Seccion>
                </>
              )}

              <Operaciones operaciones={operaciones} alMandar={mandar} className={habitos ? HUECO.lista : HUECO.ancho} />
              {habitos && <Habitos habitos={habitos} className={HUECO.habitos} />}
            </div>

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

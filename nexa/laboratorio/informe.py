"""Compara las variantes, controla contra el azar y escribe el informe."""

import csv
import time
from itertools import product
from pathlib import Path
from statistics import fmean
from typing import NamedTuple

from nexa.analisis import filtros as descarte
from nexa.analisis.estructura import invertir
from nexa.analisis.senales import ENTRADAS, OBJETIVOS, Mercado, Senal, generar
from nexa.laboratorio import graficos
from nexa.laboratorio.azar import referencia_azar
from nexa.laboratorio.simulador import (
    Operacion,
    costes_de_mt5,
    metricas,
    simular,
)
from nexa.laboratorio.tramos import contiene, gastar_reserva, limites
from nexa.mercado import velas
from nexa.riesgo.reglas import riesgo_usd

TEMPORALIDADES = {"30m": 1800, "15m": 900, "5m": 300}
FILTROS = {
    "ninguno": "sin filtro de tendencia",
    "1H": "solo a favor de 1H",
    "1H y 15m": "solo con 1H y 15m a favor",
}


class Combinacion(NamedTuple):
    liquidez: str
    entrada: str
    objetivo: str
    tendencia: str  # Filtro de tendencia: clave de FILTROS.

    def texto(self) -> str:
        return (
            f"liquidez {self.liquidez}, entrada {self.entrada}, take profit {self.objetivo}, "
            f"{FILTROS[self.tendencia]}"
        )


COMBINACIONES = [
    Combinacion(*c)
    for c in product(TEMPORALIDADES, ENTRADAS, OBJETIVOS, FILTROS)
]


def es_venta(config: dict, simbolo: str) -> bool:
    """Los mercados de `backtest.ventas` se miden vendiendo, con los precios reflejados."""
    return simbolo in config["backtest"].get("ventas", ())


def cargar_mercados(raiz: Path, config: dict) -> tuple[dict[str, Mercado], list[str]]:
    mercados, sin_datos = {}, []
    for simbolo in config["mercados"]:
        minutos = velas.ruta_historico(raiz, simbolo, 60)
        if not minutos.exists():
            sin_datos.append(simbolo)
            continue
        datos = velas.cargar(minutos)
        if es_venta(config, simbolo):
            datos = invertir(datos)
        mercados[simbolo] = Mercado(datos, config["estrategia"])
    return mercados, sin_datos


def a_favor(senal: Senal, filtro: str) -> bool:
    if filtro == "ninguno":
        return True
    if senal.tendencia_1h != "a_favor":
        return False
    return filtro == "1H" or senal.tendencia_15m == "a_favor"


def filtrar(senales: list[Senal], combinacion: Combinacion) -> list[Senal]:
    return [s for s in senales if a_favor(s, combinacion.tendencia)]


def indices_del_tramo(mercados: dict[str, Mercado], fechas: dict, periodo: str) -> dict:
    """Primera y última (+1) vela de cada mercado dentro del tramo."""
    tramos = {}
    for simbolo, mercado in mercados.items():
        indices = [j for j, e in enumerate(mercado.epochs) if contiene(fechas[periodo], e)]
        tramos[simbolo] = (indices[0], indices[-1] + 1)
    return tramos


def evaluar(mercados: dict[str, Mercado], costes: dict, config: dict, periodos: tuple[str, str]):
    """Resultados de cada combinación por mercado y periodo (tramos de `config.yaml`)."""
    fechas = limites(config)
    activos = config["estrategia"].get("filtros_activos", [])
    minutos = {s: m.minutos for s, m in mercados.items()}
    saldo = config["backtest"]["saldo_inicial"]
    salidas: dict = {}
    generadas: dict = {}
    filas, detalle = [], {}
    for combinacion in COMBINACIONES:
        for simbolo, mercado in mercados.items():
            clave = (simbolo, combinacion.liquidez, combinacion.entrada, combinacion.objetivo)
            if clave not in generadas:
                generadas[clave] = generar(
                    mercado,
                    TEMPORALIDADES[combinacion.liquidez],
                    combinacion.entrada,
                    combinacion.objetivo,
                )
            descartadas = descarte.aplicar(
                generadas[clave], activos, config["estrategia"]["filtros"]
            )
            senales = filtrar(descartadas, combinacion)
            for periodo in periodos:
                del_periodo = [
                    (simbolo, s) for s in senales if contiene(fechas[periodo], s.momento)
                ]
                operaciones, descartes = simular(
                    del_periodo, minutos, costes, config["riesgo"], saldo, salidas
                )
                detalle[(combinacion, simbolo, periodo)] = (del_periodo, operaciones)
                filas.append(
                    {
                        "mercado": simbolo,
                        "periodo": periodo,
                        **combinacion._asdict(),
                        "senales": len(del_periodo),
                        **metricas(operaciones),
                        "neto_sin_costes": round(
                            sum(o.resultado + o.costes for o in operaciones), 2
                        ),
                        "descartes_stop_lejos": descartes["stop_demasiado_lejos"],
                        "descartes_stop_cerca": descartes["stop_demasiado_cerca"],
                    }
                )
    return filas, detalle


def totales(detalle: dict, mercados: dict, combinacion: Combinacion, periodo: str) -> list:
    return [op for s in mercados for op in detalle[(combinacion, s, periodo)][1]]


def ordenar_por_entrenamiento(detalle: dict, mercados: dict, minimo: int) -> list[Combinacion]:
    """Primero las que tienen muestra suficiente; dentro de ellas, por beneficio neto."""

    def clave(combinacion):
        resumen = metricas(totales(detalle, mercados, combinacion, "entrenamiento"))
        return (resumen["operaciones"] >= minimo, resumen["neto"])

    return sorted(COMBINACIONES, key=clave, reverse=True)


def fecha(epoch: int) -> str:
    return time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(epoch))


def narrar(op: Operacion, combinacion: Combinacion, venta: bool) -> str:
    """Una operación de principio a fin, para revisarla en el gráfico."""
    s, b = op.senal, op.senal.barrida

    def precio(valor):
        return f"{abs(valor):.3f}"

    lado = "por encima de máximos" if venta else "por debajo de mínimos"
    sentido = "bajista" if venta else "alcista"
    tendencias = {
        "a_favor": sentido,
        "en_contra": "alcista" if venta else "bajista",
        "sin_tendencia": "sin tendencia clara",
    }
    pasos = [
        f"### {op.simbolo} · {'VENTA' if venta else 'COMPRA'} · {fecha(s.momento)}",
        f"1. Tendencia: 1H {tendencias[s.tendencia_1h]}, 15m {tendencias[s.tendencia_15m]}.",
        (f"2. Liquidez en {combinacion.liquidez}: zona en {precio(b.nivel)} ({lado}, "
        f"{b.toques} toque(s))."),
    ]
    if s.anticipada:
        anterior = "máximo" if venta else "mínimo"
        pasos += [
            "3. Orden pendiente unas velas pequeñas antes de la zona, sin esperar la barrida.",
            (f"4. Se llena a las {fecha(s.momento)}. El stop va pasado el {anterior} anterior "
            f"({precio(b.extremo)})."),
        ]
    else:
        pasos.append(
            f"3. Barrida confirmada al cierre de las {fecha(b.momento)}: la mecha llegó a "
            f"{precio(b.extremo)} y cerró de vuelta."
        )
    if s.cambio:
        pasos.append(f"4. Cambio de carácter en 1m a las {fecha(s.cambio)}; se espera el retroceso.")
    elif not s.anticipada:
        pasos.append("4. Entrada directa tras la barrida.")
    pasos += [
        (f"5. Entrada a {precio(s.entrada)}. Stop {precio(s.stop)}. Take profit "
        f"{precio(s.objetivo)}."),
        (f"6. Salida por {op.motivo.replace('_', ' ')} a {precio(op.salida)} el "
        f"{fecha(op.salida_momento)}. Resultado: {op.resultado:+.2f} USD."),
    ]
    return "\n".join(pasos)


def tabla(filas: list[dict]) -> str:
    columnas = list(filas[0])
    lineas = ["| " + " | ".join(columnas) + " |", "|" + "---|" * len(columnas)]
    lineas += ["| " + " | ".join(str(f[c]) for c in columnas) + " |" for f in filas]
    return "\n".join(lineas)


def guardar_csv(archivo: Path, filas: list[dict]) -> None:
    if not filas:
        return
    with archivo.open("w", newline="", encoding="utf-8") as salida:
        escritor = csv.DictWriter(salida, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)


def ejecutar(
    raiz: Path,
    config: dict,
    ejemplo: bool = False,
    entrada: str | None = None,
    tramo: str = "validacion",
    filtros: tuple[str, ...] = (),
) -> None:
    if "tramos" not in config["backtest"]:
        raise SystemExit("Faltan los tramos: define backtest.tramos en config.yaml antes de medir.")
    saldo = config["backtest"].get("saldo_inicial")
    if not saldo or saldo <= 0:
        raise SystemExit("Falta el saldo de partida: define backtest.saldo_inicial (USD) en config.yaml.")
    try:
        riesgo_usd(config["riesgo"], saldo)
    except ValueError as error:
        raise SystemExit(f"riesgo.riesgo_por_operacion_pct: {error}") from error
    fechas = limites(config)
    if filtros:  # Los de la línea de órdenes sustituyen a los de config.yaml.
        config = {**config, "estrategia": {**config["estrategia"], "filtros_activos": list(filtros)}}
    activos = config["estrategia"].get("filtros_activos", [])
    if desconocidos := set(activos) - set(descarte.FILTROS):
        raise SystemExit(f"Filtros desconocidos en filtros_activos: {', '.join(sorted(desconocidos))}.")
    if tramo == "reserva":
        gastar_reserva(raiz)
    periodos = ("entrenamiento", tramo)
    inicio = time.monotonic()
    mercados, sin_datos = cargar_mercados(raiz, config)
    if not mercados:
        raise SystemExit("No hay datos. Ejecuta antes: python -m nexa descargar")
    costes = costes_de_mt5(config, list(mercados), [s for s in mercados if es_venta(config, s)])
    minutos = {s: m.minutos for s, m in mercados.items()}
    ajustes = config["backtest"]
    filas, detalle = evaluar(mercados, costes, config, periodos)
    orden = ordenar_por_entrenamiento(detalle, mercados, ajustes["minimo_operaciones"])
    if entrada:
        # El informe y los ejemplos se centran en ese tipo de entrada.
        orden = [c for c in orden if c.entrada == entrada]
    mejor = orden[0]

    en_tramo = {p: indices_del_tramo(mercados, fechas, p) for p in periodos}

    def contra_azar(operaciones, periodo):
        """Columnas «R/op», «azar R/op» y «supera azar %» de un tramo."""
        azar = referencia_azar(
            operaciones, minutos, costes, config["riesgo"], saldo, en_tramo[periodo],
            ajustes["repeticiones_azar"], ajustes["semilla"],
        )
        por_operacion = round(sum(o.resultado / o.riesgo for o in operaciones) / len(operaciones), 3) if operaciones else 0.0
        return {
            "R/op": por_operacion,
            "azar R/op": azar.media_azar if azar else "-",
            "supera azar %": azar.supera_pct if azar else "-",
        }

    ranking = []
    for combinacion in orden[:10]:
        ops_elegida = totales(detalle, mercados, combinacion, "entrenamiento")
        ops_comprobada = totales(detalle, mercados, combinacion, tramo)
        elegida, comprobada = metricas(ops_elegida), metricas(ops_comprobada)
        ranking.append(
            {
                "combinación": combinacion.texto(),
                "ops": elegida["operaciones"],
                "aciertos %": elegida["aciertos_pct"],
                "neto": elegida["neto"],
                "caída máx.": elegida["caida_maxima"],
                **contra_azar(ops_elegida, "entrenamiento"),
                "ops (comprob.)": comprobada["operaciones"],
                "aciertos % (comprob.)": comprobada["aciertos_pct"],
                "neto (comprob.)": comprobada["neto"],
                **{f"{k} (comprob.)": v for k, v in contra_azar(ops_comprobada, tramo).items()},
                "muestra": "suficiente"
                if min(elegida["operaciones"], comprobada["operaciones"])
                >= ajustes["minimo_operaciones"]
                else "INSUFICIENTE",
            }
        )

    secciones = [
        "# Informe de backtest",
        f"Mercados: {', '.join(mercados)}. Sin datos: {', '.join(sin_datos) or 'ninguno'}.",
        (f"Entrenamiento: {fecha(fechas['entrenamiento'][0])} a {fecha(fechas['entrenamiento'][1])}. "
        f"{tramo.capitalize()}: {fecha(fechas[tramo][0])} a {fecha(fechas[tramo][1])}. Cifras en USD, "
        f"empezando con {saldo:.2f} USD y arriesgando el {config['riesgo']['riesgo_por_operacion_pct']} % del saldo actual "
        "en cada operación; una a la vez, con una cuenta aparte por mercado."),
        f"Filtros de descarte activos: {', '.join(activos) or 'ninguno'}.",
        "## Mejores combinaciones según el entrenamiento (con la referencia al azar)",
        tabla(ranking),
    ]

    positivas = sum(
        metricas(totales(detalle, mercados, c, "entrenamiento"))["neto"] > 0
        and metricas(totales(detalle, mercados, c, tramo))["neto"] > 0
        for c in COMBINACIONES
    )
    secciones.append(
        f"Combinaciones con ganancia en **los dos** periodos: {positivas} de {len(COMBINACIONES)}."
    )

    de_la_mejor = [f for f in filas if all(f[c] == v for c, v in mejor._asdict().items())]
    senales = sum(f["senales"] for f in de_la_mejor)
    cerca = sum(f["descartes_stop_cerca"] for f in de_la_mejor)
    lejos = sum(f["descartes_stop_lejos"] for f in de_la_mejor)
    secciones.append(
        f"En la mejor combinación hubo {senales} señales: {cerca} descartadas por stop "
        f"demasiado cerca para MT5 y {lejos} por stop demasiado lejos. Sin spread ni swap, el "
        f"neto total habría sido {sum(f['neto_sin_costes'] for f in de_la_mejor):.2f} USD "
        f"(con ellos, {sum(f['neto'] for f in de_la_mejor):.2f} USD)."
    )

    secciones.append(f"## Mejor combinación por mercado ({tramo})")
    secciones.append(mejor.texto())
    secciones.append(
        tabla(
            [
                {"mercado": s, **metricas(detalle[(mejor, s, tramo)][1])}
                for s in mercados
            ]
        )
    )

    conjunta, azar = [], []
    for periodo in periodos:
        candidatas = [c for s in mercados for c in detalle[(mejor, s, periodo)][0]]
        operaciones, _ = simular(candidatas, minutos, costes, config["riesgo"], saldo)
        conjunta.append({"periodo": periodo, **metricas(operaciones)})
        referencia = referencia_azar(
            operaciones, minutos, costes, config["riesgo"], saldo, en_tramo[periodo],
            ajustes["repeticiones_azar"], ajustes["semilla"],
        )
        if referencia:
            azar.append(
                f"- {periodo}: la estrategia gana {fmean(o.resultado / o.riesgo for o in operaciones):.3f} R "
                f"por operación y el azar {referencia.media_azar:.3f} R; supera al {referencia.supera_pct} % "
                f"de {referencia.series} series al azar."
            )
    secciones += [
        "## Todos los mercados a la vez, con una sola operación abierta",
        tabla(conjunta),
        "## Control contra el azar",
        "\n".join(azar) or "Sin operaciones que comparar.",
        ("Solo un porcentaje alto (por encima de 95) en el tramo final sugiere que "
        "las entradas aportan algo más que la suerte. Las series al azar sin ninguna operación "
        "se omiten, y el azar no repite el filtro de tendencia ni el tipo de señal."),
    ]

    resultados = raiz / "datos" / "resultados"
    resultados.mkdir(parents=True, exist_ok=True)
    texto = "\n\n".join(secciones) + "\n"
    (resultados / "informe.md").write_text(texto, encoding="utf-8")
    guardar_csv(resultados / "variantes.csv", filas)
    elegidas = [op for p in periodos for op in totales(detalle, mercados, mejor, p)]
    elegidas.sort(key=lambda o: o.senal.momento)
    guardar_csv(
        resultados / "operaciones_backtest.csv",
        [
            {
                "mercado": o.simbolo,
                "entrada_utc": fecha(o.senal.momento),
                "entrada": abs(o.senal.entrada),
                "stop": abs(o.senal.stop),
                "objetivo": abs(o.senal.objetivo),
                "salida_utc": fecha(o.salida_momento),
                "salida": abs(o.salida),
                "motivo": o.motivo,
                "resultado_usd": round(o.resultado, 4),
                "lote": o.lote,
                "riesgo_usd": round(o.riesgo, 4),
            }
            for o in elegidas
        ],
    )

    print(texto)
    if ejemplo:
        # Una ganadora y una perdedora por mercado, las más recientes.
        secciones_graficas = []
        for simbolo, mercado in mercados.items():
            reales = invertir(mercado.minutos) if es_venta(config, simbolo) else mercado.minutos
            for ganadora in (True, False):
                casos = [
                    o for o in elegidas if o.simbolo == simbolo and (o.resultado > 0) == ganadora
                ]
                if casos:
                    relato = narrar(casos[-1], mejor, es_venta(config, simbolo))
                    print(f"{relato}\n")
                    dibujo = graficos.graficos_operacion(
                        reales, casos[-1], TEMPORALIDADES[mejor.liquidez]
                    )
                    secciones_graficas.append((relato, dibujo))
        archivo = resultados / "graficos.html"
        archivo.write_text(
            graficos.pagina(secciones_graficas, "Combinación: " + mejor.texto()), encoding="utf-8"
        )
        print(f"Gráficos (ábrelo en el navegador): {archivo}")
    print(f"Guardado en datos/resultados/ ({time.monotonic() - inicio:.0f} s).")

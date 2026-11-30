"""Compara las variantes, controla contra el azar y escribe el informe."""

import csv
import random
import time
from itertools import product
from pathlib import Path
from typing import NamedTuple

from src import velas
from src.backtest import graficos
from src.backtest.simulador import Costes, Operacion, metricas, simular
from src.estrategia.estructura import invertir
from src.estrategia.senales import DIA, ENTRADAS, OBJETIVOS, Mercado, Senal, generar

TEMPORALIDADES = {"30m": 1800, "15m": 900, "5m": 300}
PERIODOS = ("eleccion", "comprobacion")
FILTROS = {
    "ninguno": "sin filtro de tendencia",
    "1D": "solo a favor de 1D",
    "1D y 4H": "solo con 1D y 4H a favor",
}


class Combinacion(NamedTuple):
    liquidez: str
    entrada: str
    objetivo: str
    tendencia: str  # Filtro de tendencia: clave de FILTROS.
    esperar_spike: bool

    def texto(self) -> str:
        return (
            f"liquidez {self.liquidez}, entrada {self.entrada}, take profit {self.objetivo}, "
            f"{FILTROS[self.tendencia]}, "
            f"{'esperando tras spike' if self.esperar_spike else 'sin esperar tras spike'}"
        )


COMBINACIONES = [
    Combinacion(*c)
    for c in product(TEMPORALIDADES, ENTRADAS, OBJETIVOS, FILTROS, (False, True))
]


def es_venta(simbolo: str) -> bool:
    return simbolo.startswith("CRASH")


def cargar_mercados(raiz: Path, config: dict) -> tuple[dict[str, Mercado], list[str]]:
    mercados, sin_datos = {}, []
    for simbolo in config["indices"]:
        minutos = velas.ruta_historico(raiz, simbolo, 60)
        diarias = velas.ruta_historico(raiz, simbolo, DIA)
        if not (minutos.exists() and diarias.exists()):
            sin_datos.append(simbolo)
            continue
        datos = [velas.cargar(minutos), velas.cargar(diarias)]
        if es_venta(simbolo):
            datos = [invertir(d) for d in datos]
        mercados[simbolo] = Mercado(*datos, config["estrategia"])
    return mercados, sin_datos


def a_favor(senal: Senal, filtro: str) -> bool:
    if filtro == "ninguno":
        return True
    if senal.tendencia_1d != "a_favor":
        return False
    return filtro == "1D" or senal.tendencia_4h == "a_favor"


def filtrar(senales: list[Senal], combinacion: Combinacion) -> list[Senal]:
    return [
        s
        for s in senales
        if a_favor(s, combinacion.tendencia)
        and not (combinacion.esperar_spike and s.barrida.tras_spike)
    ]


def corte_de_fechas(mercados: dict[str, Mercado], fraccion: float) -> int:
    inicio = min(m.epochs[0] for m in mercados.values())
    fin = max(m.epochs[-1] for m in mercados.values())
    return int(inicio + fraccion * (fin - inicio))


def control_azar(
    operaciones: list[Operacion],
    minutos: dict,
    costes: dict,
    reglas: dict,
    limites_periodo: dict,
    repeticiones: int,
    semilla: int,
) -> float:
    """Porcentaje de series al azar que la estrategia supera.

    Cada serie al azar repite las distancias de stop y objetivo de las operaciones reales,
    pero entra en momentos elegidos al azar del mismo índice y periodo.
    """
    azar = random.Random(semilla)
    real = sum(o.resultado for o in operaciones)
    superadas = 0
    for _ in range(repeticiones):
        falsas = []
        for op in operaciones:
            desde, hasta = limites_periodo[op.simbolo]
            j = azar.randrange(desde, hasta)
            vela = minutos[op.simbolo][j]
            escala = abs(vela.open) / abs(op.senal.entrada)
            falsa = op.senal._replace(
                momento=vela.epoch,
                indice=j,
                entrada=vela.open,
                stop=vela.open - (op.senal.entrada - op.senal.stop) * escala,
                objetivo=vela.open + (op.senal.objetivo - op.senal.entrada) * escala,
                intravela=False,
            )
            falsas.append((op.simbolo, falsa))
        simuladas, _ = simular(falsas, minutos, costes, reglas)
        superadas += real > sum(o.resultado for o in simuladas)
    return round(100 * superadas / repeticiones, 1)


def comision_usd(op: Operacion, costes: dict, reglas: dict) -> float:
    return reglas["stake"] * costes[op.simbolo].multiplicador * costes[op.simbolo].comision


def evaluar(mercados: dict[str, Mercado], costes: dict, config: dict):
    """Resultados de cada combinación por índice y periodo."""
    corte = corte_de_fechas(mercados, config["backtest"]["fraccion_eleccion"])
    minutos = {s: m.minutos for s, m in mercados.items()}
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
            senales = filtrar(generadas[clave], combinacion)
            for periodo in PERIODOS:
                del_periodo = [
                    (simbolo, s) for s in senales if (s.momento < corte) == (periodo == "eleccion")
                ]
                operaciones, descartes = simular(
                    del_periodo, minutos, costes, config["riesgo"], salidas
                )
                detalle[(combinacion, simbolo, periodo)] = (del_periodo, operaciones)
                filas.append(
                    {
                        "indice": simbolo,
                        "periodo": periodo,
                        **combinacion._asdict(),
                        "senales": len(del_periodo),
                        **metricas(operaciones),
                        "neto_sin_comision": round(
                            sum(o.resultado for o in operaciones)
                            + sum(comision_usd(o, costes, config["riesgo"]) for o in operaciones),
                            2,
                        ),
                        "descartes_stop_lejos": descartes["stop_demasiado_lejos"],
                        "descartes_stop_cerca": descartes["stop_demasiado_cerca"],
                    }
                )
    return filas, detalle, corte


def totales(detalle: dict, mercados: dict, combinacion: Combinacion, periodo: str) -> list:
    return [op for s in mercados for op in detalle[(combinacion, s, periodo)][1]]


def ordenar_por_eleccion(detalle: dict, mercados: dict, minimo: int) -> list[Combinacion]:
    """Primero las que tienen muestra suficiente; dentro de ellas, por beneficio neto."""

    def clave(combinacion):
        resumen = metricas(totales(detalle, mercados, combinacion, "eleccion"))
        return (resumen["operaciones"] >= minimo, resumen["neto"])

    return sorted(COMBINACIONES, key=clave, reverse=True)


def fecha(epoch: int) -> str:
    return time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(epoch))


def narrar(op: Operacion, combinacion: Combinacion) -> str:
    """Una operación de principio a fin, para revisarla en el gráfico."""
    venta = es_venta(op.simbolo)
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
        f"1. Tendencia: 1D {tendencias[s.tendencia_1d]}, 4H {tendencias[s.tendencia_4h]}.",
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
    raiz: Path, config: dict, ejemplo: bool = False, entrada: str | None = None
) -> None:
    inicio = time.monotonic()
    mercados, sin_datos = cargar_mercados(raiz, config)
    if not mercados:
        raise SystemExit("No hay datos. Ejecuta antes: python -m src descargar")
    costes = {s: Costes(**config["mercado"][s]) for s in mercados}
    minutos = {s: m.minutos for s, m in mercados.items()}
    ajustes = config["backtest"]
    filas, detalle, corte = evaluar(mercados, costes, config)
    orden = ordenar_por_eleccion(detalle, mercados, ajustes["minimo_operaciones"])
    if entrada:
        # El informe y los ejemplos se centran en ese tipo de entrada.
        orden = [c for c in orden if c.entrada == entrada]
    mejor = orden[0]

    ranking = []
    for combinacion in orden[:10]:
        elegida = metricas(totales(detalle, mercados, combinacion, "eleccion"))
        comprobada = metricas(totales(detalle, mercados, combinacion, "comprobacion"))
        ranking.append(
            {
                "combinación": combinacion.texto(),
                "ops": elegida["operaciones"],
                "aciertos %": elegida["aciertos_pct"],
                "neto": elegida["neto"],
                "caída máx.": elegida["caida_maxima"],
                "ops (comprob.)": comprobada["operaciones"],
                "aciertos % (comprob.)": comprobada["aciertos_pct"],
                "neto (comprob.)": comprobada["neto"],
                "muestra": "suficiente"
                if min(elegida["operaciones"], comprobada["operaciones"])
                >= ajustes["minimo_operaciones"]
                else "INSUFICIENTE",
            }
        )

    secciones = [
        "# Informe de backtest",
        f"Índices: {', '.join(mercados)}. Sin datos: {', '.join(sin_datos) or 'ninguno'}.",
        (f"Elección: hasta {fecha(corte)}. Comprobación: desde entonces. Cifras en USD, "
        f"con stake de {config['riesgo']['stake']} USD y una operación a la vez por índice."),
        "## Mejores combinaciones según el periodo de elección",
        tabla(ranking),
    ]

    positivas = sum(
        metricas(totales(detalle, mercados, c, "eleccion"))["neto"] > 0
        and metricas(totales(detalle, mercados, c, "comprobacion"))["neto"] > 0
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
        f"demasiado cerca para Deriv y {lejos} por stop demasiado lejos. Sin comisión, el "
        f"neto total habría sido {sum(f['neto_sin_comision'] for f in de_la_mejor):.2f} USD "
        f"(con comisión, {sum(f['neto'] for f in de_la_mejor):.2f} USD)."
    )

    secciones.append("## Mejor combinación por índice (comprobación)")
    secciones.append(mejor.texto())
    secciones.append(
        tabla(
            [
                {"índice": s, **metricas(detalle[(mejor, s, "comprobacion")][1])}
                for s in mercados
            ]
        )
    )

    conjunta, azar = [], []
    for periodo in PERIODOS:
        candidatas = [c for s in mercados for c in detalle[(mejor, s, periodo)][0]]
        operaciones, _ = simular(candidatas, minutos, costes, config["riesgo"])
        conjunta.append({"periodo": periodo, **metricas(operaciones)})
        tramos = {}
        for simbolo, mercado in mercados.items():
            indices = [
                j for j, e in enumerate(mercado.epochs) if (e < corte) == (periodo == "eleccion")
            ]
            tramos[simbolo] = (indices[0], indices[-1] + 1)
        if operaciones:
            percentil = control_azar(
                operaciones,
                minutos,
                costes,
                config["riesgo"],
                tramos,
                ajustes["repeticiones_azar"],
                ajustes["semilla"],
            )
            azar.append(f"- {periodo}: supera al {percentil} % de las series al azar.")
    secciones += [
        "## Todos los índices a la vez, con una sola operación abierta",
        tabla(conjunta),
        "## Control contra el azar",
        "\n".join(azar) or "Sin operaciones que comparar.",
        ("Solo un porcentaje alto (por encima de 95) en el periodo de comprobación sugiere que "
        "las entradas aportan algo más que la suerte."),
    ]

    resultados = raiz / "datos" / "resultados"
    resultados.mkdir(parents=True, exist_ok=True)
    texto = "\n\n".join(secciones) + "\n"
    (resultados / "informe.md").write_text(texto, encoding="utf-8")
    guardar_csv(resultados / "variantes.csv", filas)
    elegidas = [op for p in PERIODOS for op in totales(detalle, mercados, mejor, p)]
    elegidas.sort(key=lambda o: o.senal.momento)
    guardar_csv(
        resultados / "operaciones_backtest.csv",
        [
            {
                "indice": o.simbolo,
                "entrada_utc": fecha(o.senal.momento),
                "entrada": abs(o.senal.entrada),
                "stop": abs(o.senal.stop),
                "objetivo": abs(o.senal.objetivo),
                "salida_utc": fecha(o.salida_momento),
                "salida": abs(o.salida),
                "motivo": o.motivo,
                "resultado_usd": round(o.resultado, 4),
            }
            for o in elegidas
        ],
    )

    print(texto)
    if ejemplo:
        # Una ganadora y una perdedora por índice, las más recientes.
        secciones_graficas = []
        for simbolo, mercado in mercados.items():
            reales = invertir(mercado.minutos) if es_venta(simbolo) else mercado.minutos
            for ganadora in (True, False):
                casos = [
                    o for o in elegidas if o.simbolo == simbolo and (o.resultado > 0) == ganadora
                ]
                if casos:
                    relato = narrar(casos[-1], mejor)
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

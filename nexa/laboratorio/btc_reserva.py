"""Evaluación de la señal del público en la reserva de BTC (E8.14): una sola vez y con permiso de Miguel."""

import json
from datetime import UTC, datetime
from itertools import pairwise
from pathlib import Path
from typing import NamedTuple

from nexa.laboratorio import btc_datos, btc_publico, btc_reglas, btc_tendencia
from nexa.laboratorio.costes_binance import CostesBinance, TablaFunding
from nexa.laboratorio.tramos import limites

MINIMO_OPERACIONES = 30
SUPERA_MINIMO = 95.0  # % de series de la base con media menor que la de la señal.
CAIDA_MAXIMA_R = 20.0
MARCA = "reserva_btc_usada.json"
# Hueco máximo tolerado en la reserva, fijado mirando solo los datos ya usados (docs/12-btc-binance.md).
HUECO_VELAS = 3600
HUECO_METRICAS = 12 * 3600
HUECO_FUNDING = 9 * 3600


class Evaluacion(NamedTuple):
    control: btc_tendencia.Control
    caida: float
    total: float
    primera: int | None  # Entrada de la primera operación.
    ultima_salida: int | None


def comprobaciones(e: Evaluacion) -> list[tuple[str, bool]]:
    """El criterio de confirmación escrito en docs/12-btc-binance.md; hay que cumplirlo entero."""
    return [
        (f"al menos {MINIMO_OPERACIONES} operaciones", e.control.n >= MINIMO_OPERACIONES),
        ("R neta media tras costes mayor que 0", e.control.senal > 0),
        (f"supera al menos al {SUPERA_MINIMO:.0f} % de las series de compras tras subidas",
         e.control.supera >= SUPERA_MINIMO),
        (f"caída máxima de {CAIDA_MAXIMA_R:.0f}R o menos", e.caida <= CAIDA_MAXIMA_R),
    ]


def periodo(config: dict, primera_metrica: int, abrir: bool) -> tuple[int, int]:
    """La reserva si se abre; si no, el periodo de E8.12, que termina donde empieza la reserva."""
    fechas = limites(config, "binance")
    if abrir:
        return fechas["reserva"]
    calentamiento = primera_metrica + btc_datos.VENTANA_PERCENTIL * btc_datos.HORA
    return max(fechas["entrenamiento"][0], calentamiento), fechas["validacion"][1]


def faltan_datos(datos: list, metricas: list, cobros: list, desde: int, hasta: int) -> list[str]:
    """Series con huecos mayores que lo tolerado entre `desde` y `hasta`; solo mira sus fechas.

    Las métricas se piden también los 30 días anteriores (percentil) y solo cuentan las que traen el ratio
    de cuentas, que es la señal.
    """
    calentamiento = desde - btc_datos.VENTANA_PERCENTIL * btc_datos.HORA
    series = (
        ("velas", [v.epoch for v in datos], desde, HUECO_VELAS),
        ("métricas", [m.epoch for m in metricas if m.ratio_cuentas is not None], calentamiento, HUECO_METRICAS),
        ("funding", [c.epoch for c in cobros], desde, HUECO_FUNDING),
    )
    faltan = []
    for nombre, epochs, inicio, maximo in series:
        puntos = [inicio, *(e for e in epochs if inicio <= e < hasta), hasta]
        if any(b - a > maximo for a, b in pairwise(puntos)):
            faltan.append(nombre)
    return faltan


def evaluar(datos: list, metricas: list, cobros: list, calendario, config: dict, desde: int, hasta: int) -> Evaluacion:
    ajustes = config["binance"]
    costes = CostesBinance(ajustes["comision"], ajustes["deslizamiento"])
    granularidad = ajustes["granularidad"]
    datos = [v for v in datos if v.epoch < hasta]
    metricas = [m for m in metricas if m.epoch < hasta]
    cobros = [c for c in cobros if c.epoch < hasta]
    parametros = config["estrategia"]
    horas = btc_datos.observar(datos, metricas, cobros, calendario, parametros, costes, desde, hasta, granularidad)
    tabla = btc_reglas.resultados(
        datos, btc_publico.puntos(datos, parametros["velas_rango"], granularidad), btc_publico.CUATRO_HORAS, costes,
        TablaFunding(cobros), desde, hasta, granularidad, (btc_publico.STOP,), 1, btc_publico.VELAS_MAXIMAS,
    )
    operaciones = btc_reglas.operar(btc_publico.senales(horas), tabla, btc_publico.VARIANTE)
    if not operaciones:
        return Evaluacion(btc_tendencia.Control(0, 0.0, 0.0, 0.0, 0.0), 0.0, 0.0, None, None)
    control = btc_tendencia.comparar(
        operaciones, tabla, btc_tendencia.con_subida(horas), btc_reglas.ventanas(desde, hasta, 0, 3)
    )
    return Evaluacion(
        control, btc_reglas.caida_maxima(operaciones), sum(o.r_neto for o in operaciones),
        operaciones[0].epoch, max(o.salida for o in operaciones),
    )


def informe(e: Evaluacion, desde: int, hasta: int, abrir: bool) -> str:
    lista = comprobaciones(e)
    cumple = all(ok for _, ok in lista)
    if not abrir:
        veredicto = "Ensayo: no decide nada. La reserva no se ha tocado."
    elif cumple:
        veredicto = "Veredicto: CONFIRMADA en la reserva. Siguiente paso: seguirla en papel, no operar."
    else:
        veredicto = "Veredicto: NO confirmada. Se cierra BTC como vía de ganar dinero."
    c = e.control
    lineas = [
        "# " + ("Reserva de BTC" if abrir else "Ensayo de la evaluación de la reserva de BTC (datos ya usados)"),
        f"Del {btc_reglas._fecha(desde)} al {btc_reglas._fecha(hasta)}. Criterio en docs/12-btc-binance.md.",
        "",
        "| operaciones | R neta media | R neta total | caída (R) | base | supera % |",
        "|---|---|---|---|---|---|",
        f"| {c.n} | {c.senal:+.4f} | {e.total:+.1f} | {e.caida:.1f} | {c.base:+.4f} | {c.supera:.1f} |",
        "",
        *[f"- {'cumple' if ok else 'NO cumple'}: {texto}" for texto, ok in lista],
        "",
        f"**{veredicto}**",
    ]
    return "\n".join(lineas) + "\n"


def ejecutar(raiz: Path, config: dict, abrir: bool = False) -> str:
    resultados = raiz / "datos" / "resultados"
    marca = resultados / MARCA
    if abrir and marca.exists():
        raise SystemExit(f"La reserva de BTC ya se miró y no se repite. Resultado guardado en {marca}.")
    datos, metricas, cobros, calendario = btc_datos.cargar_todo(raiz, config)
    desde, hasta = periodo(config, metricas[0].epoch, abrir)
    if abrir:
        faltan = faltan_datos(datos, metricas, cobros, desde, hasta)
        if faltan:
            raise SystemExit(f"No se abre la reserva: hay huecos o faltan datos en {', '.join(faltan)}. "
                             "Ejecuta antes: python -m nexa descargar-binance")
    evaluacion = evaluar(datos, metricas, cobros, calendario, config, desde, hasta)
    texto = informe(evaluacion, desde, hasta, abrir)
    resultados.mkdir(parents=True, exist_ok=True)
    if abrir:  # La marca se escribe antes de enseñar nada.
        with marca.open("x", encoding="utf-8") as salida:
            json.dump({"mirada": datetime.now(UTC).isoformat(), "informe": texto}, salida, ensure_ascii=False, indent=2)
    nombre = "btc_reserva.md" if abrir else "btc_reserva_ensayo.md"
    (resultados / nombre).write_text(texto, encoding="utf-8")
    return texto

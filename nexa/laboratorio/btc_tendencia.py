"""Control de tendencia de la señal del público (E8.13): frente a compras al azar tras subidas de 24 h."""

from pathlib import Path
from statistics import fmean
from typing import NamedTuple

from nexa.laboratorio import btc_datos, btc_publico, btc_reglas
from nexa.laboratorio.btc_datos import Hora
from nexa.laboratorio.costes_binance import CostesBinance, TablaFunding
from nexa.laboratorio.tramos import limites

SERIES = 1000
SUPERA_MINIMO = 95.0  # % de series con media menor que la de la señal (DEC-053).


class Control(NamedTuple):
    n: int
    senal: float  # R neta media de la señal.
    base: float  # Media de las medias de las series.
    percentil_95: float
    supera: float  # % de series con media menor.


def con_subida(horas: list[Hora]) -> set[int]:
    """Cierres de 4H en los que el precio está por encima del de 24 h antes."""
    return {
        h.epoch for h in horas
        if h.epoch % btc_publico.CUATRO_HORAS == 0 and (h.rasgos.get("ret_24h") or 0) > 0
    }


def comparar(operaciones: list, tabla: dict, subidas: set[int], ventanas: list, series: int = SERIES) -> Control:
    base = {clave: r for clave, r in tabla.items() if clave[0] in subidas}
    medias = sorted(btc_reglas.series_azar(operaciones, {"4H": base}, ventanas, series))
    senal = fmean(o.r_neto for o in operaciones)
    return Control(
        len(operaciones), senal, fmean(medias), medias[int(0.95 * (len(medias) - 1))],
        100 * sum(m < senal for m in medias) / len(medias),
    )


def criterio(control: Control) -> list[tuple[str, bool]]:
    return [
        (f"supera al menos al {SUPERA_MINIMO:.0f} % de las series", control.supera >= SUPERA_MINIMO),
        ("R neta media de la señal mayor que 0", control.senal > 0),
        ("diferencia frente a la base mayor que 0", control.senal - control.base > 0),
    ]


def informe(control: Control, comprobaciones: list[tuple[str, bool]]) -> str:
    cumple = all(ok for _, ok in comprobaciones)
    lineas = [
        "# Control de tendencia de la señal del público (E8.13)",
        "Entrenamiento y validación; la reserva no se toca. Reglas en docs/12-btc-binance.md (DEC-053).",
        "",
        "| operaciones | R neta señal | R neta base | diferencia | p95 de la base | supera % |",
        "|---|---|---|---|---|---|",
        (f"| {control.n} | {control.senal:+.4f} | {control.base:+.4f} | {control.senal - control.base:+.4f} | "
         f"{control.percentil_95:+.4f} | {control.supera:.1f} |"),
        "",
    ]
    lineas += [f"- {'cumple' if ok else 'NO cumple'}: {texto}" for texto, ok in comprobaciones]
    lineas += ["", f"**Veredicto: {'APRUEBA' if cumple else 'NO aprueba. Se cierra BTC como vía de ganar dinero (DEC-053)'}.**"]
    return "\n".join(lineas) + "\n"


def ejecutar(raiz: Path, config: dict) -> str:
    datos, metricas, cobros, calendario = btc_datos.cargar_todo(raiz, config)
    ajustes = config["binance"]
    costes = CostesBinance(ajustes["comision"], ajustes["deslizamiento"])
    granularidad = ajustes["granularidad"]
    fechas = limites(config, "binance")
    hasta = fechas["validacion"][1]
    # Nada de la reserva llega al cálculo.
    datos = [v for v in datos if v.epoch < hasta]
    metricas = [m for m in metricas if m.epoch < hasta]
    cobros = [c for c in cobros if c.epoch < hasta]
    desde = max(fechas["entrenamiento"][0], metricas[0].epoch + btc_datos.VENTANA_PERCENTIL * btc_datos.HORA)
    parametros = config["estrategia"]
    horas = btc_datos.observar(datos, metricas, cobros, calendario, parametros, costes, desde, hasta, granularidad)
    tabla = btc_reglas.resultados(
        datos, btc_publico.puntos(datos, parametros["velas_rango"], granularidad), btc_publico.CUATRO_HORAS, costes,
        TablaFunding(cobros), desde, hasta, granularidad, (btc_publico.STOP,), 1, btc_publico.VELAS_MAXIMAS,
    )
    operaciones = btc_reglas.operar(btc_publico.senales(horas), tabla, btc_publico.VARIANTE)
    control = comparar(operaciones, tabla, con_subida(horas), btc_reglas.ventanas(desde, hasta, 0, 3))
    texto = informe(control, criterio(control))
    destino = raiz / "datos" / "resultados"
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "btc_tendencia.md").write_text(texto, encoding="utf-8")
    return texto

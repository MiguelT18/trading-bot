"""Miedo y codicia como señal de entrada en BTC (E8.15): una regla, contra el azar en días parecidos."""

import json
from itertools import pairwise
from pathlib import Path
from statistics import fmean
from typing import NamedTuple

from nexa.laboratorio import btc, btc_reglas
from nexa.laboratorio.btc_ia import Punto
from nexa.laboratorio.costes_binance import CostesBinance, TablaFunding
from nexa.laboratorio.tramos import a_epoch, limites
from nexa.mercado import miedo
from nexa.mercado.velas import Vela, agrupar

DIA = 86400
RETRASO = 3600  # El valor de un día se usa desde la 01:00 UTC.
MIEDO = 20  # Comprar con este valor o menos.
CODICIA = 80  # Vender con este valor o más.
ATR_DIAS = 14
DIAS_MAXIMOS = 24
SERIES = 1000
INICIO = "2020-01-15"  # Las velas empiezan el 2020-01-01 y el ATR pide 14 días.
SUPERA_MINIMO = 95.0
MINIMO_OPERACIONES = 30
CAIDA_MAXIMA_R = 20.0
MARCA = "miedo_confirmacion_usada.json"


class Dia(NamedTuple):
    atr: float  # De los 14 días cerrados antes.
    subio: bool  # El día anterior cerró por encima de su apertura.


class Periodo(NamedTuple):
    n: int
    compras: int
    senal: float  # R neta media.
    total: float
    caida: float
    base: float  # Media de las series.
    supera: float  # % de series con media menor.


def dias(datos: list[Vela], granularidad: int = 300) -> dict[int, Dia]:
    """ATR y dirección de cada día (00:00 UTC), solo con los días anteriores."""
    diarias = agrupar(datos, DIA, granularidad)
    rangos = [
        max(v.high - v.low, abs(v.high - previa.close), abs(v.low - previa.close))
        for previa, v in pairwise(diarias)
    ]
    resultado = {}
    for i in range(ATR_DIAS + 1, len(diarias) + 1):
        ayer = diarias[i - 1]
        resultado[ayer.epoch + DIA] = Dia(fmean(rangos[i - 1 - ATR_DIAS:i - 1]), ayer.close > ayer.open)
    return resultado


def senales(indice: list[miedo.Indice]) -> list[tuple[int, int]]:
    lista = []
    for i in indice:
        if i.valor <= MIEDO:
            lista.append((i.epoch + RETRASO, 1))
        elif i.valor >= CODICIA:
            lista.append((i.epoch + RETRASO, -1))
    return lista


def _direccion(subio: bool) -> str:
    return "1D-sube" if subio else "1D-baja"


def evaluar(datos: list[Vela], cobros: list, indice: list, config: dict, desde: int, hasta: int) -> Periodo:
    ajustes = config["binance"]
    costes = CostesBinance(ajustes["comision"], ajustes["deslizamiento"])
    granularidad = ajustes["granularidad"]
    datos = [v for v in datos if v.epoch < hasta]
    cobros = [c for c in cobros if c.epoch < hasta]
    indice = [i for i in indice if i.epoch < hasta]
    por_dia = dias(datos, granularidad)
    puntos = [Punto(d + RETRASO, info.atr) for d, info in sorted(por_dia.items())]
    tabla = btc_reglas.resultados(
        datos, puntos, DIA, costes, TablaFunding(cobros), desde, hasta, granularidad, (1,), 1, DIAS_MAXIMOS
    )
    direccion = {d + RETRASO: _direccion(info.subio) for d, info in por_dia.items()}
    tablas: dict[str, dict] = {"1D-sube": {}, "1D-baja": {}}
    for clave, resultado in tabla.items():
        tablas[direccion[clave[0]]][clave] = resultado
    hechas = btc_reglas.operar(senales(indice), tabla, btc_reglas.Variante("1D", "miedo", 1))
    operaciones = [
        o._replace(variante=btc_reglas.Variante(direccion[o.epoch], "miedo", 1)) for o in hechas
    ]
    if not operaciones:
        return Periodo(0, 0, 0.0, 0.0, 0.0, 0.0, 0.0)
    medias = btc_reglas.series_azar(operaciones, tablas, btc_reglas.ventanas(desde, hasta, 0, 3), SERIES)
    media = fmean(o.r_neto for o in operaciones)
    return Periodo(
        len(operaciones), sum(o.lado == 1 for o in operaciones), media, sum(o.r_neto for o in operaciones),
        btc_reglas.caida_maxima(operaciones), fmean(medias), 100 * sum(m < media for m in medias) / len(medias),
    )


def comprobaciones(p: Periodo) -> list[tuple[str, bool]]:
    return [
        (f"supera al menos al {SUPERA_MINIMO:.0f} % de las series", p.supera >= SUPERA_MINIMO),
        ("R neta media mayor que 0", p.senal > 0),
        (f"al menos {MINIMO_OPERACIONES} operaciones", p.n >= MINIMO_OPERACIONES),
        (f"caída máxima de {CAIDA_MAXIMA_R:.0f}R o menos", p.caida <= CAIDA_MAXIMA_R),
    ]


def aprueba(p: Periodo) -> bool:
    return all(ok for _, ok in comprobaciones(p))


def _seccion(titulo: str, p: Periodo) -> list[str]:
    return [
        f"## {titulo}",
        "| operaciones (compras) | R neta media | R neta total | caída (R) | base | supera % |",
        "|---|---|---|---|---|---|",
        f"| {p.n} ({p.compras}) | {p.senal:+.4f} | {p.total:+.1f} | {p.caida:.1f} | {p.base:+.4f} | {p.supera:.1f} |",
        "",
        *[f"- {'cumple' if ok else 'NO cumple'}: {texto}" for texto, ok in comprobaciones(p)],
        "",
    ]


def informe(descubrimiento: Periodo, confirmacion: Periodo | None) -> str:
    lineas = ["# Miedo y codicia en BTC (E8.15)", "Reglas en docs/12-btc-binance.md (DEC-055).", ""]
    lineas += _seccion("Descubrimiento (2020-01 a 2025-06)", descubrimiento)
    if confirmacion is None:
        lineas += ["La confirmación no se mira: el descubrimiento no aprueba.", ""]
    else:
        lineas += _seccion("Confirmación (2025-07 a 2026-11; ventana ya abierta antes, no es virgen)", confirmacion)
    bien = confirmacion is not None and aprueba(descubrimiento) and aprueba(confirmacion)
    lineas.append(
        "**Veredicto: APRUEBA. Se puede proponer una prueba con noticias o X, preguntando antes de pagar.**" if bien
        else "**Veredicto: NO aprueba. El sentimiento solo sirve como contexto en Zentora, no para entradas.**"
    )
    return "\n".join(lineas) + "\n"


def ejecutar(raiz: Path, config: dict) -> str:
    if not miedo.ruta(raiz).exists():
        raise SystemExit("No hay índice de miedo y codicia. Ejecuta antes: python -m nexa descargar-miedo")
    datos, _ = btc.cargar(raiz, config)
    cobros = btc.binance.cargar_funding(btc.binance.ruta_funding(raiz, config["binance"]["simbolo"]))
    indice = miedo.cargar(miedo.ruta(raiz))
    fechas = limites(config, "binance")
    descubrimiento = evaluar(datos, cobros, indice, config, a_epoch(INICIO), fechas["validacion"][1])
    resultados = raiz / "datos" / "resultados"
    resultados.mkdir(parents=True, exist_ok=True)
    marca = resultados / MARCA
    confirmacion = None
    if aprueba(descubrimiento):
        if marca.exists():  # Se miró ya: se repite lo guardado, sin volver a calcular.
            confirmacion = Periodo(*json.loads(marca.read_text(encoding="utf-8")))
        else:
            confirmacion = evaluar(datos, cobros, indice, config, *fechas["reserva"])
            with marca.open("x", encoding="utf-8") as salida:
                json.dump(confirmacion, salida)
    texto = informe(descubrimiento, confirmacion)
    (resultados / "btc_miedo.md").write_text(texto, encoding="utf-8")
    return texto

"""Simula las operaciones de una lista de señales y calcula sus métricas."""

from collections import Counter
from typing import NamedTuple

from nexa.analisis.senales import Senal
from nexa.mercado.velas import Vela
from nexa.riesgo.reglas import (
    DIA,
    HOLGURA,
    Limites,
    lote_maximo,
    motivo_distancias,
    riesgo_usd,
)


class Costes(NamedTuple):
    """Especificación de un símbolo en MT5 (`mercados` de config.yaml)."""

    contrato: float  # USD por unidad de precio y lote.
    spread: float  # En unidades de precio. Se paga al entrar: se compra al ask.
    distancia_minima: float  # Mínimo entre el precio y el stop o el objetivo.
    swap_anual: float  # Fracción anual del valor de la posición, por noche.
    swap_dias: tuple[float, ...]  # Peso de cada noche, de domingo a sábado.
    lote_minimo: float
    lote_paso: float
    lote_maximo: float
    swap_precio: float = 0.0  # Coste por noche en unidades de precio (swap en puntos).


class Operacion(NamedTuple):
    simbolo: str
    senal: Senal
    salida_momento: int
    salida: float
    motivo: str  # stop, objetivo o fin_de_datos
    resultado: float  # USD, ya con el spread y el swap
    costes: float = 0.0  # USD de spread y swap incluidos en el resultado
    riesgo: float = 0.0  # USD que se perdían en el stop, con el spread: 1R
    lote: float = 0.0


def resolver(minutos: list[Vela], senal: Senal) -> tuple[int, float, str]:
    """Momento (cierre de la vela), precio y motivo de salida. Ante la duda, cuenta el stop."""
    for j in range(senal.indice, len(minutos)):
        vela = minutos[j]
        entrada_en_esta = j == senal.indice
        if vela.low <= senal.stop:
            # Si abre ya por debajo del stop, se ejecuta al precio de apertura, que es peor.
            precio = senal.stop if entrada_en_esta else min(senal.stop, vela.open)
            return vela.epoch + 60, precio, "stop"
        # Si se entró a mitad de vela, su máximo pudo ocurrir antes de la entrada.
        if vela.high >= senal.objetivo and not (entrada_en_esta and senal.intravela):
            return vela.epoch + 60, senal.objetivo, "objetivo"
    return minutos[-1].epoch + 60, minutos[-1].close, "fin_de_datos"


def swap_usd(entrada: float, momento: int, salida: int, lote: float, costes: Costes) -> float:
    """Swap de las noches (cambio de día UTC **(supuesto)**) que la operación está abierta."""
    noches = range(momento // DIA + 1, salida // DIA + 1)
    # Se cobra el día que termina; el 1970-01-01 fue jueves (domingo = 0).
    peso = sum(costes.swap_dias[(dia - 1 + 4) % 7] for dia in noches)
    por_noche = costes.swap_anual / 365 * abs(entrada) + costes.swap_precio
    return peso * por_noche * costes.contrato * lote


def resultado_usd(
    entrada: float, salida: float, lote: float, costes: Costes, swap: float = 0.0
) -> tuple[float, float]:
    """(resultado, costes) en USD. Se entra al ask: el spread se paga al abrir."""
    spread = costes.spread * costes.contrato * lote
    bruto = (salida - entrada) * costes.contrato * lote
    return bruto - spread - swap, spread + swap


def costes_de_mt5(config: dict, simbolos: list[str], ventas: list[str] = ()) -> dict[str, Costes]:
    """Lee la especificación de cada mercado; falla si falta alguno o no cotiza en USD."""
    leidos = {}
    for simbolo in simbolos:
        datos = config["mercados"].get(simbolo)
        if datos is None:
            raise SystemExit(f"Faltan los datos de MT5 de {simbolo} en config.yaml (mercados).")
        if datos["moneda"] != "USD":
            raise SystemExit(f"El backtest aún no convierte {datos['moneda']} a USD: quita {simbolo}.")
        swap = datos["swap_corto" if simbolo in ventas else "swap_largo"]
        punto = datos.get("punto")
        leidos[simbolo] = Costes(
            contrato=datos["contrato"],
            spread=datos["spread"],
            distancia_minima=0.0,  # MT5 puede exigir una: Deriv no la publica.
            swap_anual=0.0 if punto else -swap / 100 * 365 / 360,
            swap_dias=(1,) * 7,  # Todas las noches, sin noche triple (supuesto).
            lote_minimo=datos["lote_minimo"],
            lote_paso=datos["lote_minimo"],  # Supuesto: múltiplos del mínimo.
            lote_maximo=datos["lote_maximo"],
            swap_precio=-swap * punto if punto else 0.0,
        )
    return leidos


def simular(
    candidatas: list[tuple[str, Senal]],
    mercados: dict[str, list[Vela]],
    costes: dict[str, Costes],
    reglas: dict,
    saldo: float,
    salidas: dict | None = None,
) -> tuple[list[Operacion], Counter]:
    """Aplica los límites de riesgo a las señales, ordenadas por momento de entrada.

    Cada operación arriesga el porcentaje por operación del saldo actual, que empieza en `saldo`. Como solo hay
    una abierta a la vez, el riesgo abierto (total y entre correlacionados) no pasa del de esa operación.
    """
    limites = Limites(reglas, saldo)
    operaciones: list[Operacion] = []
    descartes: Counter = Counter()
    salidas = {} if salidas is None else salidas
    for simbolo, senal in sorted(candidatas, key=lambda c: c[1].momento):
        coste = costes[simbolo]
        por_lote = -resultado_usd(senal.entrada, senal.stop, 1.0, coste)[0]
        lote = lote_maximo(
            por_lote, riesgo_usd(reglas, limites.saldo) + HOLGURA,
            coste.lote_paso, coste.lote_minimo, coste.lote_maximo,
        )
        motivo = motivo_distancias(
            senal.entrada - senal.stop, senal.objetivo - senal.entrada, coste.distancia_minima
        ) or limites.motivo_rechazo(senal.momento, lote is not None)
        if motivo:
            descartes[motivo] += 1
            continue
        clave = (simbolo, senal.indice, senal.stop, senal.objetivo, senal.intravela)
        if clave not in salidas:
            salidas[clave] = resolver(mercados[simbolo], senal)
        momento, precio, razon = salidas[clave]
        swap = swap_usd(senal.entrada, senal.momento, momento, lote, coste)
        resultado, gastos = resultado_usd(senal.entrada, precio, lote, coste, swap)
        limites.registrar(senal.momento, momento, resultado)
        operaciones.append(
            Operacion(simbolo, senal, momento, precio, razon, resultado, gastos, por_lote * lote, lote)
        )
    return operaciones, descartes


def metricas(operaciones: list[Operacion]) -> dict:
    neto = pico = caida = 0.0
    racha = peor_racha = aciertos = 0
    for op in sorted(operaciones, key=lambda o: o.salida_momento):
        neto += op.resultado
        pico = max(pico, neto)
        caida = max(caida, pico - neto)
        if op.resultado > 0:
            aciertos += 1
            racha = 0
        else:
            racha += 1
            peor_racha = max(peor_racha, racha)
    total = len(operaciones)
    return {
        "operaciones": total,
        "aciertos_pct": round(100 * aciertos / total, 1) if total else 0.0,
        "neto": round(neto, 2),
        "peor_racha": peor_racha,
        "caida_maxima": round(caida, 2),
    }

"""Simula las operaciones de una lista de señales y calcula sus métricas."""

from collections import Counter
from typing import NamedTuple

from zentora.analisis.senales import Senal
from zentora.mercado.velas import Vela
from zentora.riesgo.reglas import DIA, Limites, motivo_distancias


class Costes(NamedTuple):
    """Especificación de un símbolo en MT5 (`mt5.simbolos` de config.yaml)."""

    contrato: float  # USD por unidad de precio y lote.
    spread: float  # En unidades de precio. Se paga al entrar: se compra al ask.
    distancia_minima: float  # Mínimo entre el precio y el stop o el objetivo.
    swap_anual: float  # Fracción anual del valor de la posición, por noche.
    swap_dias: tuple[float, ...]  # Peso de cada noche, de domingo a sábado.
    lote_minimo: float
    lote_paso: float
    lote_maximo: float


class Operacion(NamedTuple):
    simbolo: str
    senal: Senal
    salida_momento: int
    salida: float
    motivo: str  # stop, objetivo o fin_de_datos
    resultado: float  # USD, ya con el spread y el swap
    costes: float = 0.0  # USD de spread y swap incluidos en el resultado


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
    return peso * costes.swap_anual / 365 * abs(entrada) * costes.contrato * lote


def resultado_usd(
    entrada: float, salida: float, lote: float, costes: Costes, swap: float = 0.0
) -> tuple[float, float]:
    """(resultado, costes) en USD. Se entra al ask: el spread se paga al abrir."""
    spread = costes.spread * costes.contrato * lote
    bruto = (salida - entrada) * costes.contrato * lote
    return bruto - spread - swap, spread + swap


def validar_lote(lote: float, costes: Costes) -> None:
    """El lote debe estar entre el mínimo y el máximo y ser múltiplo del paso."""
    pasos = (lote - costes.lote_minimo) / costes.lote_paso
    if not costes.lote_minimo <= lote <= costes.lote_maximo or abs(pasos - round(pasos)) > 1e-6:
        raise ValueError(
            f"Lote {lote} no válido: entre {costes.lote_minimo} y {costes.lote_maximo}, "
            f"de {costes.lote_paso} en {costes.lote_paso}."
        )


def costes_de_mt5(config: dict, simbolos: list[str]) -> dict[str, Costes]:
    """Lee la especificación de cada símbolo; falla si falta alguno."""
    leidos = {}
    for simbolo in simbolos:
        datos = config["mt5"]["simbolos"].get(simbolo)
        if datos is None:
            raise SystemExit(f"Faltan los datos de MT5 de {simbolo} en config.yaml (mt5.simbolos).")
        unidad = 10 ** -datos["digitos"]
        leidos[simbolo] = Costes(
            contrato=datos["contrato"],
            spread=datos["spread_visto"],
            distancia_minima=datos["niveles_stop_puntos"] * unidad,
            swap_anual=-datos["swap_largo"] / 100,
            swap_dias=tuple(datos["swap_dias"]),
            lote_minimo=datos["lote_minimo"],
            lote_paso=datos["lote_paso"],
            lote_maximo=datos["lote_maximo"],
        )
    return leidos


def simular(
    candidatas: list[tuple[str, Senal]],
    mercados: dict[str, list[Vela]],
    costes: dict[str, Costes],
    reglas: dict,
    salidas: dict | None = None,
) -> tuple[list[Operacion], Counter]:
    """Aplica los límites de riesgo a las señales, ordenadas por momento de entrada."""
    limites = Limites(reglas)
    operaciones: list[Operacion] = []
    descartes: Counter = Counter()
    salidas = {} if salidas is None else salidas
    for simbolo, senal in sorted(candidatas, key=lambda c: c[1].momento):
        lote = reglas["lote"]
        coste = costes[simbolo]
        perdida = -resultado_usd(senal.entrada, senal.stop, lote, coste)[0]
        motivo = motivo_distancias(
            senal.entrada - senal.stop, senal.objetivo - senal.entrada, coste.distancia_minima
        ) or limites.motivo_rechazo(senal.momento, perdida)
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
        operaciones.append(Operacion(simbolo, senal, momento, precio, razon, resultado, gastos))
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

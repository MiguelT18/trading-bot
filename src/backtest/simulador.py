"""Simula las operaciones de una lista de señales y calcula sus métricas."""

from collections import Counter
from typing import NamedTuple

from src.estrategia.senales import Senal
from src.riesgo.reglas import Limites, motivo_importes
from src.velas import Vela


class Costes(NamedTuple):
    multiplicador: float
    comision: float  # Fracción del volumen (stake × multiplicador).


class Operacion(NamedTuple):
    simbolo: str
    senal: Senal
    salida_momento: int
    salida: float
    motivo: str  # stop, objetivo o fin_de_datos
    resultado: float  # USD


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


def resultado_usd(entrada: float, salida: float, stake: float, costes: Costes) -> float:
    """Ganancia con multiplicadores. Nunca se pierde más que el stake."""
    variacion = (salida - entrada) / abs(entrada)  # abs: en Crash los precios van reflejados.
    return max(-stake, stake * costes.multiplicador * (variacion - costes.comision))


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
        stake = reglas["stake"]
        perdida = -resultado_usd(senal.entrada, senal.stop, stake, costes[simbolo])
        escala = stake * costes[simbolo].multiplicador / abs(senal.entrada)
        motivo = motivo_importes(
            (senal.entrada - senal.stop) * escala, (senal.objetivo - senal.entrada) * escala, reglas
        ) or limites.motivo_rechazo(senal.momento, perdida)
        if motivo:
            descartes[motivo] += 1
            continue
        clave = (simbolo, senal.indice, senal.stop, senal.objetivo, senal.intravela)
        if clave not in salidas:
            salidas[clave] = resolver(mercados[simbolo], senal)
        momento, precio, razon = salidas[clave]
        resultado = resultado_usd(senal.entrada, precio, stake, costes[simbolo])
        limites.registrar(senal.momento, momento, resultado)
        operaciones.append(Operacion(simbolo, senal, momento, precio, razon, resultado))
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

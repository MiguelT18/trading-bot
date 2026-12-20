"""Referencia al azar: las mismas operaciones, con la misma frecuencia, stop, objetivo y costes."""

import random
from statistics import fmean
from typing import NamedTuple

from nexa.laboratorio.simulador import Operacion, simular


class Azar(NamedTuple):
    media_azar: float  # R por operación (1R = pérdida hasta el stop), promedio de las series al azar.
    supera_pct: float  # % de series al azar con peor resultado por operación que la estrategia.
    series: int  # Series al azar con alguna operación, sobre las que se calcula.


def referencia_azar(
    operaciones: list[Operacion],
    minutos: dict,
    costes: dict,
    reglas: dict,
    saldo: float,
    limites_periodo: dict,
    repeticiones: int,
    semilla: int,
) -> Azar | None:
    """Compara el resultado por operación con el de entradas al azar del mismo índice y tramo.

    Cada serie al azar repite las distancias de stop y objetivo de las operaciones reales, pero
    entra en momentos al azar. Las reglas de riesgo pueden descartar alguna de sus entradas
    (por ejemplo, las que coinciden en el tiempo), así que se comparan **promedios por
    operación** y no totales, para que tener menos operaciones no regale ventaja. Se comparan en R porque el lote
    cambia con el saldo.
    """
    if not operaciones:
        return None
    azar = random.Random(semilla)
    real = fmean(o.resultado / o.riesgo for o in operaciones)
    medias = []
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
        simuladas, _ = simular(falsas, minutos, costes, reglas, saldo)
        if simuladas:
            medias.append(fmean(o.resultado / o.riesgo for o in simuladas))
    if not medias:
        return None
    superadas = sum(real > m for m in medias)
    return Azar(round(fmean(medias), 3), round(100 * superadas / len(medias), 1), len(medias))

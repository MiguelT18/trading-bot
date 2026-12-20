"""Límite inferior de la media de R por bootstrap de días, para juzgar resultados de operaciones."""

import random
from statistics import NormalDist, fmean

DIA = 86400
ALFA = 0.05  # Se reparte entre las variantes: corrección de Bonferroni.


def limite_inferior(operaciones: list, variantes: int = 1, repeticiones: int = 500, semilla: int = 1) -> float:
    """Límite inferior de la media de `r_neto`: bootstrap por días (las operaciones de un día van juntas)."""
    por_dia: dict[int, list[float]] = {}
    for op in operaciones:
        por_dia.setdefault(op.epoch // DIA, []).append(op.r_neto)
    dias = [(sum(v), len(v)) for v in por_dia.values()]
    if len(dias) < 2:
        return float("-inf")
    azar = random.Random(semilla)
    medias = []
    for _ in range(repeticiones):
        muestra = [azar.choice(dias) for _ in dias]
        medias.append(sum(s for s, _ in muestra) / sum(n for _, n in muestra))
    media = fmean(medias)
    desviacion = (sum((m - media) ** 2 for m in medias) / (len(medias) - 1)) ** 0.5
    z = NormalDist().inv_cdf(1 - ALFA / variantes)  # Una cola, repartida entre las variantes.
    return fmean(op.r_neto for op in operaciones) - z * desviacion

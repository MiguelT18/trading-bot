"""Compara la tendencia de un activo en 1D, 4H, 1H, 30m, 15m y 1m, un activo cada vez."""

import bisect
from itertools import combinations
from pathlib import Path
from typing import NamedTuple

from zentora.analisis.medidas import medir
from zentora.mercado.velas import Vela, agrupar, cargar, ruta_historico

DIA = 86400
TEMPORALIDADES = (("1D", DIA), ("4H", 14400), ("1H", 3600), ("30m", 1800), ("15m", 900), ("1m", 60))


class Resumen(NamedTuple):
    simbolo: str
    n: int
    muestras: int
    medias: dict[str, tuple[float, float, float]]  # |F|, ER y R² medios por temporalidad
    con_mayoria: dict[str, float]  # acuerdo de signo con la mayoría del resto
    pares: dict[tuple[str, str], float]  # acuerdo de signo por pares


def series(raiz: Path, simbolo: str) -> dict[str, list[Vela]]:
    """Velas del activo en cada temporalidad; las de 1H a 15m salen de las de 1 minuto."""
    minuto = cargar(ruta_historico(raiz, simbolo, 60))
    resultado = {}
    for nombre, granularidad in TEMPORALIDADES:
        if granularidad == DIA:
            resultado[nombre] = cargar(ruta_historico(raiz, simbolo, DIA))
        elif granularidad == 60:
            resultado[nombre] = minuto
        else:
            resultado[nombre] = agrupar(minuto, granularidad)
    return resultado


def _signo(valor: float) -> int:
    return (valor > 0) - (valor < 0)


def analizar(
    simbolo: str, datos: dict[str, list[Vela]], n: int = 20, paso_horas: int = 1
) -> Resumen:
    """Mide las últimas `n` velas cerradas de cada temporalidad, cada `paso_horas` horas."""
    nombres = [nombre for nombre, _ in TEMPORALIDADES]
    duracion = dict(TEMPORALIDADES)
    cierres = {t: [v.epoch + duracion[t] for v in datos[t]] for t in nombres}
    minuto = datos["1m"]
    suma = {t: [0.0, 0.0, 0.0] for t in nombres}
    iguales_pares = {p: 0 for p in combinations(nombres, 2)}
    iguales_mayoria = {t: 0 for t in nombres}
    muestras = 0
    if minuto:
        instante = max(cierres[t][n] if len(cierres[t]) > n else 10**12 for t in nombres)
        while instante <= minuto[-1].epoch:
            medidas = {}
            for t in nombres:
                k = bisect.bisect_right(cierres[t], instante)
                if k >= n:
                    medidas[t] = medir(datos[t][k - n : k])
            if len(medidas) == len(nombres):
                muestras += 1
                signos = {t: _signo(m.fuerza) for t, m in medidas.items()}
                for t, m in medidas.items():
                    suma[t][0] += abs(m.fuerza)
                    suma[t][1] += m.eficiencia
                    suma[t][2] += m.r2
                    resto = sum(s for o, s in signos.items() if o != t)
                    iguales_mayoria[t] += signos[t] == _signo(resto)
                for a, b in iguales_pares:
                    iguales_pares[a, b] += signos[a] == signos[b]
            instante += paso_horas * 3600
    total = muestras or 1
    return Resumen(
        simbolo,
        n,
        muestras,
        {t: tuple(x / total for x in suma[t]) for t in nombres},
        {t: iguales_mayoria[t] / total for t in nombres},
        {p: iguales_pares[p] / total for p in iguales_pares},
    )


def mostrar(resumen: Resumen) -> list[str]:
    """Líneas de texto con el resumen de un activo."""
    lineas = [
        f"{resumen.simbolo}: {resumen.muestras} muestras, N = {resumen.n} velas",
        "  Temporalidad  |F| medio  ER medio  R2 medio  Acuerdo con la mayoría",
    ]
    for t, (f, er, r2) in resumen.medias.items():
        lineas.append(f"  {t:<12}  {f:>8.2f}  {er:>8.2f}  {r2:>8.2f}  {resumen.con_mayoria[t]:>12.1%}")
    lineas.append("  Acuerdo de signo por pares (50 % es el azar):")
    for (a, b), valor in sorted(resumen.pares.items(), key=lambda par: -par[1]):
        lineas.append(f"    {a:>3} - {b:<3}  {valor:.1%}")
    lineas.append(
        "  Aviso: el 1m sale inflado (el rango típico es minúsculo y mandan los spikes) y las "
        "muestras del 1D se solapan mucho."
    )
    return lineas

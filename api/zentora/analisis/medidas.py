"""Medidas matemáticas de dirección, fuerza y limpieza de un tramo de velas."""

from bisect import bisect_right
from itertools import pairwise
from statistics import median
from typing import NamedTuple

from zentora.mercado.velas import Vela


class Medidas(NamedTuple):
    fuerza: float  # F = avance / (rango típico * raíz(N - 1)). El signo es la dirección.
    eficiencia: float  # ER = avance / camino recorrido, de 0 a 1.
    r2: float  # Parecido de los cierres a una recta, de 0 a 1.


ESTADOS = {"alcista": "a_favor", "bajista": "en_contra", "lateral": "sin_tendencia"}


def medir(velas: list[Vela]) -> Medidas:
    """Medidas sobre los cierres de las N velas recibidas."""
    n = len(velas)
    if n < 3:
        return Medidas(0.0, 0.0, 0.0)
    cierres = [v.close for v in velas]
    avance = cierres[-1] - cierres[0]
    camino = sum(abs(b - a) for a, b in pairwise(cierres))
    rango = median(v.high - v.low for v in velas)
    medio_i, medio_c = (n - 1) / 2, sum(cierres) / n
    sxy = sum((i - medio_i) * (c - medio_c) for i, c in enumerate(cierres))
    sxx = sum((i - medio_i) ** 2 for i in range(n))
    syy = sum((c - medio_c) ** 2 for c in cierres)
    return Medidas(
        fuerza=avance / (rango * (n - 1) ** 0.5) if rango else 0.0,
        eficiencia=abs(avance) / camino if camino else 0.0,
        r2=sxy**2 / (sxx * syy) if syy else 0.0,
    )


def direccion(fuerza: float, umbral: float) -> str:
    """Lateral si la fuerza no llega al umbral; si llega, manda el signo."""
    if abs(fuerza) < umbral or fuerza == 0:
        return "lateral"
    return "alcista" if fuerza > 0 else "bajista"


class SerieDireccion:
    """Medidas y dirección en cada momento, sin usar velas aún no cerradas."""

    def __init__(self, velas: list[Vela], granularidad: int, n: int, umbral: float):
        self._momentos = [v.epoch + granularidad for v in velas]
        self._medidas = [
            Medidas(0.0, 0.0, 0.0) if i + 1 < n else medir(velas[i + 1 - n : i + 1])
            for i in range(len(velas))
        ]
        self._estados = [
            "sin_tendencia" if i + 1 < n else ESTADOS[direccion(m.fuerza, umbral)]
            for i, m in enumerate(self._medidas)
        ]

    def _posicion(self, momento: int) -> int:
        return bisect_right(self._momentos, momento) - 1

    def en(self, momento: int) -> str:
        posicion = self._posicion(momento)
        return self._estados[posicion] if posicion >= 0 else "sin_tendencia"

    def medidas_en(self, momento: int) -> Medidas:
        """Fuerza, eficiencia y R² de la última vela cerrada (ceros si aún no hay N velas)."""
        posicion = self._posicion(momento)
        return self._medidas[posicion] if posicion >= 0 else Medidas(0.0, 0.0, 0.0)

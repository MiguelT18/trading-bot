"""Costes de una operación en futuros de Binance (E8.2): comisión, deslizamiento y funding, en R."""

from bisect import bisect_left, bisect_right
from typing import NamedTuple

from nexa.mercado.binance import Funding


class CostesBinance(NamedTuple):
    comision: float  # Fracción del nominal por lado (taker: orden a mercado).
    deslizamiento: float  # Fracción del precio por lado, siempre en contra.


class TablaFunding:
    """Cobros de funding ordenados, para sumar los que caen mientras una posición está abierta."""

    def __init__(self, cobros: list[Funding]):
        self._epochs = [c.epoch for c in cobros]
        acumulado, total = [0.0], 0.0
        for c in cobros:
            total += c.tasa
            acumulado.append(total)
        self._acumulado = acumulado

    def suma(self, desde: int, hasta: int) -> float:
        """Suma de las tasas cobradas en (desde, hasta]: al abrir justo en un cobro, ese no se paga."""
        i = bisect_right(self._epochs, desde)
        j = bisect_right(self._epochs, hasta)
        return self._acumulado[j] - self._acumulado[i] if j > i else 0.0

    def hay_datos(self, desde: int, hasta: int) -> bool:
        return bisect_left(self._epochs, desde) < bisect_right(self._epochs, hasta)


def resultado_r(
    lado: int,
    entrada: float,
    stop: float,
    salida: float,
    costes: CostesBinance,
    funding: float = 0.0,
) -> tuple[float, float]:
    """R bruta y R neta de una operación, por unidad de BTC.

    `lado` es 1 (compra) o -1 (venta). R bruta = avance a favor / distancia al stop, sin costes.
    R neta = resultado con costes / pérdida si salta el stop con costes (1R). `funding` es la suma de
    tasas cobradas durante la operación: con tasa positiva, el comprador paga y el vendedor cobra. Se
    aplica sobre el nominal de entrada **(supuesto: Binance usa el precio de marca de cada cobro)**.
    """
    distancia = abs(entrada - stop)
    if distancia == 0:
        raise ValueError("El stop no puede estar en la entrada.")
    if (stop - entrada) * lado > 0:
        raise ValueError("El stop debe quedar en contra de la operación.")
    bruto = lado * (salida - entrada) / distancia

    def neto(precio_salida: float, con_funding: bool) -> float:
        compra = entrada * (1 + lado * costes.deslizamiento)
        venta = precio_salida * (1 - lado * costes.deslizamiento)
        comision = costes.comision * (compra + venta)
        pago_funding = lado * funding * entrada if con_funding else 0.0
        return lado * (venta - compra) - comision - pago_funding

    riesgo = -neto(stop, False)  # Lo que se pierde si salta el stop, sin funding.
    return bruto, neto(salida, True) / riesgo

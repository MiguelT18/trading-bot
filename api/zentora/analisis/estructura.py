"""Puntos de giro, tendencia, rango típico y spikes."""

from bisect import bisect_right
from statistics import median

from zentora.mercado.velas import Vela


def invertir(velas: list[Vela]) -> list[Vela]:
    """Refleja los precios, para tratar una venta en Crash como una compra.

    Toda la estrategia está escrita en sentido de compra. Aplicar la función dos veces
    devuelve las velas originales.
    """
    return [Vela(v.epoch, -v.open, -v.low, -v.high, -v.close) for v in velas]


def es_minimo_giro(velas: list[Vela], k: int, n: int) -> bool:
    """Mínimo menor que el de las n velas anteriores y no mayor que el de las n siguientes."""
    if k < n or k + n >= len(velas):
        return False
    bajo = velas[k].low
    return all(bajo < velas[j].low for j in range(k - n, k)) and all(
        bajo <= velas[j].low for j in range(k + 1, k + n + 1)
    )


def es_maximo_giro(velas: list[Vela], k: int, n: int) -> bool:
    if k < n or k + n >= len(velas):
        return False
    alto = velas[k].high
    return all(alto > velas[j].high for j in range(k - n, k)) and all(
        alto >= velas[j].high for j in range(k + 1, k + n + 1)
    )


def tendencia(maximos: list[float], minimos: list[float]) -> str:
    """`a_favor` si máximos y mínimos de giro suben, `en_contra` si bajan."""
    if len(maximos) < 2 or len(minimos) < 2:
        return "sin_tendencia"
    if maximos[-1] > maximos[-2] and minimos[-1] > minimos[-2]:
        return "a_favor"
    if maximos[-1] < maximos[-2] and minimos[-1] < minimos[-2]:
        return "en_contra"
    return "sin_tendencia"


class SerieTendencia:
    """Tendencia conocida en cada momento, sin usar información posterior."""

    def __init__(self, velas: list[Vela], granularidad: int, n: int):
        self._momentos: list[int] = []
        self._estados: list[str] = []
        maximos: list[float] = []
        minimos: list[float] = []
        for i in range(len(velas)):
            k = i - n  # El giro en k solo se conoce al cerrar la vela i.
            if es_maximo_giro(velas[: i + 1], k, n):
                maximos.append(velas[k].high)
            if es_minimo_giro(velas[: i + 1], k, n):
                minimos.append(velas[k].low)
            self._momentos.append(velas[i].epoch + granularidad)
            self._estados.append(tendencia(maximos, minimos))

    def en(self, momento: int) -> str:
        posicion = bisect_right(self._momentos, momento) - 1
        return self._estados[posicion] if posicion >= 0 else "sin_tendencia"


def rango_tipico(velas: list[Vela], i: int, ventana: int) -> float | None:
    """Mediana del rango de las velas anteriores a i (la actual no cuenta)."""
    if i < ventana:
        return None
    return median(v.high - v.low for v in velas[i - ventana : i])


def es_spike(vela: Vela, rango: float, veces: float) -> bool:
    """Spike a favor de la operación: vela alcista mucho mayor de lo normal."""
    return vela.close > vela.open and vela.high - vela.low > veces * rango

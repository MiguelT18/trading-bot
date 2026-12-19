"""Zonas de liquidez y barridas (manipulación), en sentido de compra."""

from collections.abc import Iterator
from typing import NamedTuple

from zentora.analisis.estructura import (
    es_maximo_giro,
    es_minimo_giro,
    es_spike,
    rango_tipico,
)
from zentora.mercado.velas import Vela


class Barrida(NamedTuple):
    momento: int  # Cierre de la vela que confirma la barrida.
    nivel: float  # Zona de liquidez barrida.
    toques: int  # Mínimos casi iguales que la formaban.
    extremo: float  # Punto más bajo de la mecha.
    rango: float  # Rango típico en ese momento.
    objetivos: tuple[float, ...]  # Máximos de giro todavía sin tomar.
    tras_spike: bool


class Estado(NamedTuple):
    """Lo que se sabe al cerrar una vela."""

    momento: int  # Cierre de la vela.
    barrida: Barrida | None
    zonas: list[list]  # Zonas vigentes: [nivel, toques, índice del último toque, número].
    minimos: list[float]  # Mínimos de giro todavía sin perder.
    maximos: tuple[float, ...]  # Máximos de giro todavía sin tomar.
    rango: float | None
    tras_spike: bool


def recorrer(velas: list[Vela], granularidad: int, parametros: dict) -> Iterator[Estado]:
    """Recorre las velas en orden: lo que entrega en cada momento no depende del futuro."""
    n = parametros["giro_bajas"]
    ventana = parametros["velas_rango"]
    zonas: list[list] = []
    maximos: list[float] = []
    minimos: list[float] = []
    spikes: list[bool] = []
    creadas = 0

    for i, vela in enumerate(velas):
        rango = rango_tipico(velas, i, ventana)
        spikes.append(rango is not None and es_spike(vela, rango, parametros["spike_veces"]))
        tras_spike = any(spikes[-parametros["spike_espera"] :])
        maximos = [m for m in maximos if vela.high < m]
        minimos = [m for m in minimos if vela.low > m]

        barridas_aqui = []
        vivas = []
        for zona in zonas:
            if i - zona[2] > parametros["vida_zona"]:
                continue
            if vela.low < zona[0]:
                # Perforada: es barrida si cierra de vuelta arriba; si no, la zona se rompe.
                if vela.close > zona[0]:
                    barridas_aqui.append(zona)
                continue
            vivas.append(zona)
        zonas = vivas

        barrida = None
        if barridas_aqui and rango:
            zona = max(barridas_aqui, key=lambda z: (z[1], -z[0]))
            barrida = Barrida(
                momento=vela.epoch + granularidad,
                nivel=zona[0],
                toques=zona[1],
                extremo=vela.low,
                rango=rango,
                objetivos=tuple(maximos),
                tras_spike=tras_spike,
            )

        # Los giros se confirman n velas después.
        k = i - n
        hasta_ahora = velas[max(0, k - n) : i + 1]
        centro = k - max(0, k - n)
        if k >= 0 and es_maximo_giro(hasta_ahora, centro, n):
            maximos.append(velas[k].high)
        if k >= 0 and rango and es_minimo_giro(hasta_ahora, centro, n):
            bajo = velas[k].low
            minimos.append(bajo)
            tolerancia = parametros["tolerancia_iguales"] * rango
            iguales = next((z for z in zonas if abs(z[0] - bajo) <= tolerancia), None)
            if iguales:
                iguales[0] = min(iguales[0], bajo)
                iguales[1] += 1
                iguales[2] = k
            else:
                creadas += 1
                zonas.append([bajo, 1, k, creadas])

        yield Estado(
            vela.epoch + granularidad,
            barrida,
            [list(z) for z in zonas],
            list(minimos),
            tuple(maximos),
            rango,
            tras_spike,
        )


def buscar_barridas(velas: list[Vela], granularidad: int, parametros: dict) -> list[Barrida]:
    return [e.barrida for e in recorrer(velas, granularidad, parametros) if e.barrida]

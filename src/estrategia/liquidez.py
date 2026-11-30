"""Zonas de liquidez y barridas (manipulación), en sentido de compra."""

from typing import NamedTuple

from src.estrategia.estructura import (
    es_maximo_giro,
    es_minimo_giro,
    es_spike,
    rango_tipico,
)
from src.velas import Vela


class Barrida(NamedTuple):
    momento: int  # Cierre de la vela que confirma la barrida.
    nivel: float  # Zona de liquidez barrida.
    toques: int  # Mínimos casi iguales que la formaban.
    extremo: float  # Punto más bajo de la mecha.
    rango: float  # Rango típico en ese momento.
    objetivos: tuple[float, ...]  # Máximos de giro todavía sin tomar.
    tras_spike: bool


def buscar_barridas(velas: list[Vela], granularidad: int, parametros: dict) -> list[Barrida]:
    """Recorre las velas en orden: lo que devuelve en cada momento no depende del futuro."""
    n = parametros["giro_bajas"]
    ventana = parametros["velas_rango"]
    zonas: list[list] = []  # [nivel, toques, índice del último toque]
    maximos: list[float] = []
    spikes: list[bool] = []
    barridas: list[Barrida] = []

    for i, vela in enumerate(velas):
        rango = rango_tipico(velas, i, ventana)
        spikes.append(rango is not None and es_spike(vela, rango, parametros["spike_veces"]))
        maximos = [m for m in maximos if vela.high < m]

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

        if barridas_aqui and rango:
            zona = max(barridas_aqui, key=lambda z: (z[1], -z[0]))
            barridas.append(
                Barrida(
                    momento=vela.epoch + granularidad,
                    nivel=zona[0],
                    toques=zona[1],
                    extremo=vela.low,
                    rango=rango,
                    objetivos=tuple(maximos),
                    tras_spike=any(spikes[-parametros["spike_espera"] :]),
                )
            )

        # Los giros se confirman n velas después.
        k = i - n
        hasta_ahora = velas[max(0, k - n) : i + 1]
        centro = k - max(0, k - n)
        if k >= 0 and es_maximo_giro(hasta_ahora, centro, n):
            maximos.append(velas[k].high)
        if k >= 0 and rango and es_minimo_giro(hasta_ahora, centro, n):
            bajo = velas[k].low
            tolerancia = parametros["tolerancia_iguales"] * rango
            iguales = next((z for z in zonas if abs(z[0] - bajo) <= tolerancia), None)
            if iguales:
                iguales[0] = min(iguales[0], bajo)
                iguales[1] += 1
                iguales[2] = k
            else:
                zonas.append([bajo, 1, k])
    return barridas

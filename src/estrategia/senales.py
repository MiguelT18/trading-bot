"""Señales de entrada: directa o tras pullback, con stop loss y take profit."""

from bisect import bisect_left
from typing import NamedTuple

from src.estrategia.estructura import SerieTendencia, es_maximo_giro
from src.estrategia.liquidez import Barrida, buscar_barridas
from src.velas import Vela, agrupar

ENTRADAS = ("directa", "pullback")
OBJETIVOS = ("liquidez", "2R")
DIA = 86400
CUATRO_HORAS = 14400


class Senal(NamedTuple):
    momento: int  # Inicio de la vela de 1m en la que se entra.
    indice: int  # Posición de esa vela.
    entrada: float
    stop: float
    objetivo: float
    intravela: bool  # La entrada ocurre a mitad de vela (orden en el retroceso).
    tendencia_1d: str
    tendencia_4h: str
    barrida: Barrida
    cambio: int | None  # Momento del cambio de carácter (solo pullback).


class Entrada(NamedTuple):
    indice: int
    precio: float
    intravela: bool
    alto: float  # Máximo alcanzado desde la barrida: esa liquidez ya está tomada.
    cambio: int | None


class Mercado:
    """Datos de un índice ya preparados, en sentido de compra."""

    def __init__(self, minutos: list[Vela], diarias: list[Vela], parametros: dict):
        self.minutos = minutos
        self.parametros = parametros
        self.epochs = [v.epoch for v in minutos]
        self.diaria = SerieTendencia(diarias, DIA, parametros["giro_altas"])
        self.cuatro_horas = SerieTendencia(
            agrupar(minutos, CUATRO_HORAS), CUATRO_HORAS, parametros["giro_altas"]
        )
        n = parametros["giro_bajas"]
        # Máximos menores de 1m: (primera vela en la que ya se conocen, precio).
        self.maximos_menores = [
            (k + n + 1, minutos[k].high) for k in range(len(minutos)) if es_maximo_giro(minutos, k, n)
        ]
        self._conocidos_desde = [m[0] for m in self.maximos_menores]
        self._barridas: dict[int, list[Barrida]] = {}

    def barridas(self, granularidad: int) -> list[Barrida]:
        if granularidad not in self._barridas:
            velas = agrupar(self.minutos, granularidad)
            self._barridas[granularidad] = buscar_barridas(velas, granularidad, self.parametros)
        return self._barridas[granularidad]

    def ultimo_maximo_menor(self, j: int) -> float | None:
        posicion = bisect_left(self._conocidos_desde, j + 1) - 1
        return self.maximos_menores[posicion][1] if posicion >= 0 else None

    def entrada_directa(self, barrida: Barrida) -> Entrada | None:
        j = bisect_left(self.epochs, barrida.momento)
        if j >= len(self.minutos):
            return None
        precio = self.minutos[j].open
        return Entrada(j, precio, False, precio, None)

    def entrada_pullback(self, barrida: Barrida) -> Entrada | None:
        limite = barrida.momento + self.parametros["plazo_pullback_min"] * 60
        retroceso = self.parametros["retroceso"]
        j = bisect_left(self.epochs, barrida.momento)
        alto = float("-inf")
        cambio = None
        while j < len(self.minutos) and self.epochs[j] < limite:
            vela = self.minutos[j]
            if cambio is None:
                if vela.low < barrida.extremo:
                    return None
                alto = max(alto, vela.high)
                referencia = self.ultimo_maximo_menor(j)
                if referencia is not None and vela.close > referencia:
                    cambio = vela.epoch + 60
            else:
                # El nivel se calcula con lo visto antes de esta vela.
                nivel = alto - retroceso * (alto - barrida.extremo)
                if vela.low <= nivel:
                    return Entrada(j, min(nivel, vela.open), True, alto, cambio)
                alto = max(alto, vela.high)
            j += 1
        return None


def generar(mercado: Mercado, granularidad: int, entrada: str, objetivo: str) -> list[Senal]:
    parametros = mercado.parametros
    buscar = mercado.entrada_directa if entrada == "directa" else mercado.entrada_pullback
    senales = []
    for barrida in mercado.barridas(granularidad):
        hallada = buscar(barrida)
        if hallada is None:
            continue
        stop = barrida.extremo - parametros["margen_stop"] * barrida.rango
        if hallada.precio <= stop:
            continue
        if objetivo == "liquidez":
            tomado = max(hallada.precio, hallada.alto)
            libres = [m for m in barrida.objetivos if m > tomado]
            if not libres:
                continue
            precio_objetivo = min(libres)
        else:
            precio_objetivo = hallada.precio + parametros["objetivo_r"] * (hallada.precio - stop)
        momento = mercado.epochs[hallada.indice]
        senales.append(
            Senal(
                momento=momento,
                indice=hallada.indice,
                entrada=hallada.precio,
                stop=stop,
                objetivo=precio_objetivo,
                intravela=hallada.intravela,
                tendencia_1d=mercado.diaria.en(barrida.momento),
                tendencia_4h=mercado.cuatro_horas.en(barrida.momento),
                barrida=barrida,
                cambio=hallada.cambio,
            )
        )
    # Con pullback, una barrida posterior puede llenarse antes que una anterior.
    return sorted(senales, key=lambda s: s.momento)

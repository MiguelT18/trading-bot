"""Señales de entrada: directa, tras pullback o anticipada, con stop y take profit."""

from bisect import bisect_left
from itertools import pairwise
from statistics import median
from typing import NamedTuple

from zentora.analisis.estructura import es_maximo_giro
from zentora.analisis.liquidez import Barrida, buscar_barridas, recorrer
from zentora.analisis.medidas import SerieDireccion
from zentora.mercado.velas import Vela, agrupar

ENTRADAS = ("directa", "pullback", "anticipada")
OBJETIVOS = ("liquidez", "2R")
HORA = 3600
QUINCE_MINUTOS = 900
CUATRO_HORAS = 14400


class Senal(NamedTuple):
    momento: int  # Inicio de la vela de 1m en la que se entra.
    indice: int  # Posición de esa vela.
    entrada: float
    stop: float
    objetivo: float
    intravela: bool  # La entrada ocurre a mitad de vela (orden en el retroceso).
    tendencia_1h: str
    tendencia_15m: str
    barrida: Barrida
    cambio: int | None  # Momento del cambio de carácter (solo pullback).
    # En la anticipada, `barrida` describe la zona todavía sin barrer y su `extremo`
    # es el mínimo anterior, bajo el que va el stop.
    anticipada: bool = False
    # Medidas conocidas al entrar, para los filtros de descarte (E1.6). Los valores por defecto
    # solo sirven para construir señales a mano: la fuerza 0 sí la descarta `fuerza_debil`.
    fuerza_1h: float = 0.0  # F de 1H en sentido de compra: positiva si la tendencia es a favor.
    eficiencia_15m: float = 1.0  # ER de 15m: cerca de 0, el precio va y viene en una banda.
    tendencia_4h: str = "a_favor"
    eficiencia_retroceso: float | None = None  # ER del retroceso del pullback (solo pullback).


class Entrada(NamedTuple):
    indice: int
    precio: float
    intravela: bool
    alto: float  # Máximo alcanzado desde la barrida: esa liquidez ya está tomada.
    cambio: int | None
    inicio_retroceso: int | None = None  # Vela del máximo desde el que retrocede (solo pullback).


def eficiencia_de(cierres: list[float]) -> float | None:
    """Avance neto entre camino recorrido, de 0 a 1; `None` con menos de 3 cierres."""
    if len(cierres) < 3:
        return None
    camino = sum(abs(b - a) for a, b in pairwise(cierres))
    return abs(cierres[-1] - cierres[0]) / camino if camino else 0.0


class Mercado:
    """Datos de un índice ya preparados, en sentido de compra."""

    def __init__(self, minutos: list[Vela], parametros: dict):
        self.minutos = minutos
        self.parametros = parametros
        self.epochs = [v.epoch for v in minutos]
        # Tendencia por fuerza (DEC-024), con N y umbral ajustados a las marcas de Miguel.
        tendencia = parametros["tendencia"]
        self.hora = SerieDireccion(agrupar(minutos, HORA), HORA, **tendencia["1H"])
        self.quince = SerieDireccion(
            agrupar(minutos, QUINCE_MINUTOS), QUINCE_MINUTOS, **tendencia["15m"]
        )
        self.cuatro_horas = SerieDireccion(
            agrupar(minutos, CUATRO_HORAS), CUATRO_HORAS, **tendencia["4H"]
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
        j_alto = j
        cambio = None
        while j < len(self.minutos) and self.epochs[j] < limite:
            vela = self.minutos[j]
            if cambio is None:
                if vela.low < barrida.extremo:
                    return None
                if vela.high > alto:
                    alto, j_alto = vela.high, j
                referencia = self.ultimo_maximo_menor(j)
                if referencia is not None and vela.close > referencia:
                    cambio = vela.epoch + 60
            else:
                # El nivel se calcula con lo visto antes de esta vela.
                nivel = alto - retroceso * (alto - barrida.extremo)
                if vela.low <= nivel:
                    return Entrada(j, min(nivel, vela.open), True, alto, cambio, j_alto)
                if vela.high > alto:
                    alto, j_alto = vela.high, j
            j += 1
        return None


def vela_pequena(minutos: list[Vela], j: int, ventana: int) -> float | None:
    """Tamaño normal de las velas contrarias al spike antes de `j`: el "pip" de Miguel."""
    cuerpos = [v.open - v.close for v in minutos[max(0, j - ventana) : j] if v.close < v.open]
    return median(cuerpos) if cuerpos else None


def entradas_anticipadas(mercado: Mercado, granularidad: int) -> list[tuple[Barrida, Entrada]]:
    """Orden pendiente unas velas pequeñas antes de la zona; una sola vez por zona."""
    parametros = mercado.parametros
    minutos = mercado.minutos
    usadas: set[int] = set()
    halladas = []
    for estado in recorrer(agrupar(minutos, granularidad), granularidad, parametros):
        if not estado.rango:
            continue
        # La orden vale mientras se forma la vela siguiente.
        inicio = bisect_left(mercado.epochs, estado.momento)
        fin = bisect_left(mercado.epochs, estado.momento + granularidad)
        cuerpo = vela_pequena(minutos, inicio, parametros["ventana_vela_pequena"])
        if cuerpo is None:
            continue
        for nivel, toques, _, numero in estado.zonas:
            margen = parametros["tolerancia_iguales"] * estado.rango
            anteriores = [m for m in estado.minimos if m < nivel - margen]
            if numero in usadas or not anteriores:
                continue
            orden = nivel + parametros["velas_antes"] * cuerpo
            for j in range(max(inicio, 1), fin):
                # Solo cuenta si el precio llega a la orden bajando.
                if minutos[j - 1].close > orden and minutos[j].low <= orden:
                    precio = min(orden, minutos[j].open)
                    alto = max([precio, *(v.high for v in minutos[inicio:j])])
                    zona = Barrida(
                        momento=estado.momento,
                        nivel=nivel,
                        toques=toques,
                        extremo=max(anteriores),
                        rango=estado.rango,
                        objetivos=estado.maximos,
                        tras_spike=estado.tras_spike,
                    )
                    halladas.append((zona, Entrada(j, precio, True, alto, None)))
                    usadas.add(numero)
                    break
    return halladas


def generar(mercado: Mercado, granularidad: int, entrada: str, objetivo: str) -> list[Senal]:
    parametros = mercado.parametros
    anticipada = entrada == "anticipada"
    if anticipada:
        candidatas = entradas_anticipadas(mercado, granularidad)
    else:
        buscar = mercado.entrada_directa if entrada == "directa" else mercado.entrada_pullback
        candidatas = [(b, buscar(b)) for b in mercado.barridas(granularidad)]
    senales = []
    for barrida, hallada in candidatas:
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
        retroceso = None
        if hallada.inicio_retroceso is not None:
            # Solo velas cerradas antes de la que se entra.
            cierres = [v.close for v in mercado.minutos[hallada.inicio_retroceso : hallada.indice]]
            retroceso = eficiencia_de(cierres)
        # La anticipada solo conoce lo ocurrido hasta que se llena la orden.
        conocido = momento if anticipada else barrida.momento
        senales.append(
            Senal(
                momento=momento,
                indice=hallada.indice,
                entrada=hallada.precio,
                stop=stop,
                objetivo=precio_objetivo,
                intravela=hallada.intravela,
                tendencia_1h=mercado.hora.en(conocido),
                tendencia_15m=mercado.quince.en(conocido),
                barrida=barrida,
                cambio=hallada.cambio,
                anticipada=anticipada,
                fuerza_1h=mercado.hora.medidas_en(conocido).fuerza,
                eficiencia_15m=mercado.quince.medidas_en(conocido).eficiencia,
                tendencia_4h=mercado.cuatro_horas.en(conocido),
                eficiencia_retroceso=retroceso,
            )
        )
    # Con pullback, una barrida posterior puede llenarse antes que una anterior.
    return sorted(senales, key=lambda s: s.momento)

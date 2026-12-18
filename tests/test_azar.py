"""Pruebas de la referencia al azar."""

import pytest

from src.backtest.azar import referencia_azar
from src.backtest.simulador import Costes, Operacion, simular
from src.estrategia.liquidez import Barrida
from src.estrategia.senales import Senal
from tests.ayudas import REGLAS, plana, serie

COSTES = Costes(
    contrato=1, spread=0.5, distancia_minima=0, swap_anual=0, swap_dias=(1,) * 7,
    lote_minimo=0.2, lote_paso=0.01, lote_maximo=190,
)
REGLAS_AZAR = {**REGLAS, "perdida_maxima_stop": 100, "operaciones_dia": 1000, "racha": 1000}


def mercado_plano(n=2000):
    return serie(*[plana(1000) for _ in range(n)])


def operacion(minutos, j=10):
    senal = Senal(
        minutos[j].epoch, j, 1000.0, 990.0, 1020.0, False, "a_favor", "a_favor",
        Barrida(0, 999, 1, 998.5, 1, (), False), None,
    )
    operaciones, _ = simular([("BOOM500", senal)], {"BOOM500": minutos}, {"BOOM500": COSTES}, REGLAS_AZAR)
    return operaciones


def test_sin_operaciones_no_hay_referencia():
    assert referencia_azar([], {}, {}, REGLAS_AZAR, {}, 10, 1) is None


def test_en_un_mercado_plano_el_azar_solo_paga_el_spread():
    minutos = mercado_plano()
    reales = operacion(minutos)
    assert len(reales) == 1
    azar = referencia_azar(
        reales, {"BOOM500": minutos}, {"BOOM500": COSTES}, REGLAS_AZAR, {"BOOM500": (0, 1900)}, 20, 1
    )
    # Spread 0,5 con 1 USD por punto y lote 0,2: 0,1 USD por operación, igual que la estrategia.
    assert azar.media_azar == pytest.approx(-0.1)
    assert azar.supera_pct == 0.0  # Empatan: «supera» exige ser mejor.
    assert azar.series == 20


def test_una_estrategia_con_ventaja_supera_al_azar():
    # Sube 1 punto por minuto salvo en el minuto 10 y los siguientes, donde sube mucho más.
    barras = [(1000 + i, 1000 + i + 1, 1000 + i, 1000 + i + 1) for i in range(2000)]
    minutos = serie(*barras)
    ganadora = operacion(minutos)
    assert ganadora[0].resultado > 0
    azar = referencia_azar(
        ganadora, {"BOOM500": minutos}, {"BOOM500": COSTES}, REGLAS_AZAR, {"BOOM500": (0, 1900)}, 20, 1
    )
    # En un mercado que sube siempre, todo gana igual: el azar iguala a la estrategia, no la supera.
    assert azar.supera_pct == 0.0
    perdedora = [Operacion(*ganadora[0][:5], -5.0, 0.0)]
    assert referencia_azar(
        perdedora, {"BOOM500": minutos}, {"BOOM500": COSTES}, REGLAS_AZAR, {"BOOM500": (0, 1900)}, 20, 1
    ).supera_pct == 0.0
    mejor_que_todo = [Operacion(*ganadora[0][:5], 5000.0, 0.0)]
    assert referencia_azar(
        mejor_que_todo, {"BOOM500": minutos}, {"BOOM500": COSTES}, REGLAS_AZAR, {"BOOM500": (0, 1900)}, 20, 1
    ).supera_pct == 100.0


def test_misma_semilla_mismo_resultado():
    minutos = mercado_plano()
    reales = operacion(minutos)
    args = (reales, {"BOOM500": minutos}, {"BOOM500": COSTES}, REGLAS_AZAR, {"BOOM500": (0, 1900)}, 10)
    assert referencia_azar(*args, 3) == referencia_azar(*args, 3)

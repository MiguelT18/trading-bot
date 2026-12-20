"""Pruebas de la referencia al azar."""

import pytest

from nexa.analisis.liquidez import Barrida
from nexa.analisis.senales import Senal
from nexa.laboratorio.azar import referencia_azar
from nexa.laboratorio.simulador import Costes, Operacion, simular
from tests.ayudas import REGLAS, plana, serie

COSTES = Costes(
    contrato=1, spread=0.5, distancia_minima=0, swap_anual=0, swap_dias=(1,) * 7,
    lote_minimo=0.2, lote_paso=0.01, lote_maximo=190,
)
REGLAS_AZAR = {**REGLAS, "operaciones_dia": 1000, "racha": 1000}

SALDO = 1000


def mercado_plano(n=2000):
    return serie(*[plana(1000) for _ in range(n)])


def operacion(minutos, j=10):
    senal = Senal(
        minutos[j].epoch, j, 1000.0, 990.0, 1020.0, False, "a_favor", "a_favor",
        Barrida(0, 999, 1, 998.5, 1, ()), None,
    )
    operaciones, _ = simular([("XAUUSD", senal)], {"XAUUSD": minutos}, {"XAUUSD": COSTES}, REGLAS_AZAR, SALDO)
    return operaciones


def test_sin_operaciones_no_hay_referencia():
    assert referencia_azar([], {}, {}, REGLAS_AZAR, SALDO, {}, 10, 1) is None


def test_en_un_mercado_plano_el_azar_solo_paga_el_spread():
    minutos = mercado_plano()
    reales = operacion(minutos)
    assert len(reales) == 1
    azar = referencia_azar(
        reales, {"XAUUSD": minutos}, {"XAUUSD": COSTES}, REGLAS_AZAR, SALDO, {"XAUUSD": (0, 1900)}, 20, 1
    )
    # Spread 0,5 y stop a 10 puntos: cada operación pierde 0,5 / 10,5 R, igual que la estrategia.
    assert azar.media_azar == pytest.approx(-1 / 21, abs=1e-3)
    assert azar.supera_pct == 0.0  # Empatan: «supera» exige ser mejor.
    assert azar.series == 20


def test_una_estrategia_con_ventaja_supera_al_azar():
    # Sube 1 punto por minuto salvo en el minuto 10 y los siguientes, donde sube mucho más.
    barras = [(1000 + i, 1000 + i + 1, 1000 + i, 1000 + i + 1) for i in range(2000)]
    minutos = serie(*barras)
    ganadora = operacion(minutos)
    assert ganadora[0].resultado > 0
    azar = referencia_azar(
        ganadora, {"XAUUSD": minutos}, {"XAUUSD": COSTES}, REGLAS_AZAR, SALDO, {"XAUUSD": (0, 1900)}, 20, 1
    )
    # En un mercado que sube siempre, todo gana igual: el azar iguala a la estrategia, no la supera.
    assert azar.supera_pct == 0.0
    perdedora = [Operacion(*ganadora[0][:5], -5.0, 0.0, 1.0)]
    assert referencia_azar(
        perdedora, {"XAUUSD": minutos}, {"XAUUSD": COSTES}, REGLAS_AZAR, SALDO, {"XAUUSD": (0, 1900)}, 20, 1
    ).supera_pct == 0.0
    mejor_que_todo = [Operacion(*ganadora[0][:5], 5000.0, 0.0, 1.0)]
    assert referencia_azar(
        mejor_que_todo, {"XAUUSD": minutos}, {"XAUUSD": COSTES}, REGLAS_AZAR, SALDO, {"XAUUSD": (0, 1900)}, 20, 1
    ).supera_pct == 100.0


def test_misma_semilla_mismo_resultado():
    minutos = mercado_plano()
    reales = operacion(minutos)
    args = (reales, {"XAUUSD": minutos}, {"XAUUSD": COSTES}, REGLAS_AZAR, SALDO, {"XAUUSD": (0, 1900)}, 10)
    assert referencia_azar(*args, 3) == referencia_azar(*args, 3)


def real(resultado=0.0):
    """Operación inventada: entrada 1000, stop 990 (10 de distancia), objetivo 1020."""
    senal = Senal(
        0, 0, 1000.0, 990.0, 1020.0, False, "a_favor", "a_favor",
        Barrida(0, 999, 1, 998.5, 1, ()), None,
    )
    return Operacion("XAUUSD", senal, 60, 1000.0, "stop", resultado, 0.0, 1.0)


def llamar(minutos, tramo, operaciones=None, repeticiones=20):
    return referencia_azar(
        operaciones or [real()], {"XAUUSD": minutos}, {"XAUUSD": COSTES}, REGLAS_AZAR, SALDO,
        {"XAUUSD": tramo}, repeticiones, 1,
    )


def test_las_entradas_al_azar_caen_dentro_del_tramo():
    # Hasta la vela 600 el precio baja 0,1 por minuto (toda entrada lejos del final toca el stop);
    # después sube (toda entrada gana).
    bajada = [(1000 - 0.1 * i, 1000 - 0.1 * i + 0.05, 1000 - 0.1 * i - 0.05, 1000 - 0.1 * i - 0.1)
              for i in range(600)]
    subida = [(940 + 0.1 * i, 940 + 0.1 * i + 0.15, 940 + 0.1 * i - 0.05, 940 + 0.1 * i + 0.1)
              for i in range(1400)]
    minutos = serie(*bajada, *subida)
    # La estrategia ni gana ni pierde (0): «supera» cuenta las series al azar que pierden. Con una
    # sola operación por serie, basta una entrada fuera del tramo para que ese porcentaje cambie.
    en_la_bajada = llamar(minutos, (0, 300), repeticiones=50)
    assert en_la_bajada.supera_pct == 100.0  # Todas las series pierden.
    assert en_la_bajada.media_azar < 0
    en_la_subida = llamar(minutos, (700, 1100), repeticiones=50)
    assert en_la_subida.supera_pct == 0.0  # Ninguna serie pierde.
    assert en_la_subida.media_azar > 0


def test_las_distancias_se_escalan_por_el_precio_de_entrada():
    # Mercado a 2000 con una sola caída corta a 1985: el stop real (10 de 1000) escalado vale 20.
    barras = [plana(2000)] * 1500 + [(2000, 2001, 1985, 2000)] + [plana(2000)] * 499
    minutos = serie(*barras)
    azar = llamar(minutos, (0, 1000))
    # Con el stop escalado (1980) la caída no lo toca y solo se paga el spread: 0,5 / 20,5 R.
    # Sin escalar (1990) tocaría el stop y se perdería 1R.
    assert azar.media_azar == pytest.approx(-1 / 41, abs=1e-3)


def test_las_series_sin_operaciones_se_omiten():
    # Un tramo de una sola vela: todas las series entran a la vez y solo cabe una operación.
    minutos = mercado_plano()
    azar = llamar(minutos, (5, 6), [real(), real()], repeticiones=10)
    assert azar.series == 10
    # Operaciones que el riesgo siempre rechaza: ninguna serie tiene operaciones, no hay referencia.
    sin_cabida = referencia_azar(
        [real()], {"XAUUSD": minutos}, {"XAUUSD": COSTES._replace(distancia_minima=1000)},
        REGLAS_AZAR, SALDO, {"XAUUSD": (0, 100)}, 10, 1,
    )
    assert sin_cabida is None

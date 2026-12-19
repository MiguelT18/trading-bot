"""Pruebas de la economía del activo (E1.14)."""

import pytest

from src.backtest.economia import Modelo, limite_inferior, resumir, simular
from tests.ayudas import serie

SIN_COSTES = Modelo(0.0, 0.0, (1,) * 7)
CON_COSTES = Modelo(0.5, 0.0, (1,) * 7)
STOPS, TIEMPOS = (2, 4), (30, 60)
N = 400  # Velas de la serie.


def operar(barras, modelo=SIN_COSTES, desde=0, hasta=10**9):
    minutos = serie(*barras)
    return simular(minutos, modelo, 10, desde, hasta, paso=30, stops=STOPS, tiempos=TIEMPOS)


def plana(precio=1000.0):
    return (precio, precio + 1, precio - 1, precio)  # Rango típico 2.


def por(ops, stop, tiempo):
    return [o for o in ops if o.stop == stop and o.tiempo == tiempo]


def test_mercado_plano_sin_costes_da_cero_y_con_costes_pierde_el_spread():
    ops = operar([plana()] * N)
    assert ops and all(o.r_bruto == 0 and o.r_neto == 0 and not o.parada for o in ops)
    # Stop a 2 rangos = 4; el spread de 0,5 cuesta 0,5 / (4 + 0,5) de R.
    con = operar([plana()] * N, CON_COSTES)
    assert all(o.r_neto == pytest.approx(-0.5 / 4.5) for o in por(con, 2, 30))
    assert all(o.r_bruto == 0 for o in con)


def test_una_caida_salta_el_stop_y_pierde_una_r():
    # Cae 1 por minuto: el stop a 2 rangos (4) salta pronto, el de 4 rangos (8) también.
    bajada = [(1000.0 - i, 1000.0 - i + 0.5, 1000.0 - i - 0.5, 1000.0 - i - 1) for i in range(N)]
    ops = operar(bajada, CON_COSTES)
    assert all(o.parada for o in ops)
    # Sale al nivel del stop, sin salto: -1 R en bruto y con el spread incluido en el denominador.
    assert all(o.r_bruto == pytest.approx(-1, abs=0.3) for o in ops)
    assert all(o.r_neto == pytest.approx(-1, abs=0.3) for o in ops)


def test_un_hueco_bajo_el_stop_sale_a_la_apertura_y_pierde_mas_de_una_r():
    huecos = [plana()] * 120 + [(900.0, 901.0, 899.0, 900.0)] * 280
    ops = [o for o in operar(huecos) if o.parada]
    assert ops
    assert all(o.r_bruto < -1 for o in ops)


def test_una_subida_se_cierra_por_tiempo_y_gana():
    subida = [(1000.0 + i, 1001.0 + i, 999.5 + i, 1000.5 + i) for i in range(N)]
    ops = por(operar(subida), 2, 30)
    assert ops and not any(o.parada for o in ops)
    assert all(o.r_bruto > 0 for o in ops)  # Cierra 30 velas más arriba.


def test_el_swap_resta_por_cada_noche_abierta():
    modelo = Modelo(0.0, 0.365, (1,) * 7)  # 0,1 % del precio por noche.
    minutos = serie(*[plana()] * 3000)
    # Tiempo máximo de 2 días (2880 min), entrando al principio del día: cruza 2 medianoches.
    ops = simular(minutos, modelo, 10, 0, 10**9, paso=30, stops=(2,), tiempos=(2880,))
    con_swap = [o for o in ops if o.r_neto < o.r_bruto]
    assert con_swap
    # 0,1 % de 1000 = 1 de precio por noche, sobre una pérdida de 4: 0,25 R por noche, 2 noches.
    assert all(o.r_neto == pytest.approx(-0.5, abs=1e-6) for o in con_swap)


def test_no_entra_si_no_caben_los_tiempos_antes_del_limite():
    minutos = serie(*[plana()] * N)
    limite = minutos[200].epoch
    ops = simular(minutos, SIN_COSTES, 10, 0, limite, paso=30, stops=STOPS, tiempos=TIEMPOS)
    assert ops
    assert max(o.epoch for o in ops) + max(TIEMPOS) * 60 <= limite


def test_el_resumen_y_el_limite_inferior():
    subida = [(1000.0 + i, 1001.0 + i, 999.5 + i, 1000.5 + i) for i in range(1500)]
    filas = {(f.stop, f.tiempo): f for f in resumir(operar(subida))}
    assert filas[(2, 30)].r_neto > 0 and filas[(2, 30)].parada_pct == 0
    # Un mercado plano nunca es «positivo»: la media vale 0 y el límite inferior no pasa de 0.
    planas = {(f.stop, f.tiempo): f for f in resumir(operar([plana()] * 1500))}
    assert not any(f.positiva for f in planas.values())
    assert limite_inferior([]) == float("-inf")

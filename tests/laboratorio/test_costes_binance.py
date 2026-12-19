"""Pruebas de los costes de Binance (E8.2), con cuentas a mano."""

import pytest

from nexa.laboratorio.costes_binance import CostesBinance, TablaFunding, resultado_r
from nexa.mercado.binance import Funding

SIN = CostesBinance(0.0, 0.0)
TAKER = CostesBinance(0.0005, 0.0)


def test_sin_costes_la_r_neta_es_la_bruta():
    assert resultado_r(1, 100.0, 90.0, 120.0, SIN) == (2.0, 2.0)
    assert resultado_r(-1, 100.0, 110.0, 95.0, SIN) == (0.5, 0.5)


def test_salta_el_stop_es_menos_una_r_con_y_sin_costes():
    bruto, neto = resultado_r(1, 100.0, 99.0, 99.0, CostesBinance(0.0005, 0.0001))
    assert bruto == -1.0
    assert neto == pytest.approx(-1.0)


def test_comision_a_mano():
    # Compra a 100, stop 99, sale a 102. Comisión 0,05 % por lado.
    # Riesgo: 1 + 0,0005 * (100 + 99) = 1,0995. Resultado: 2 - 0,0005 * (100 + 102) = 1,899.
    bruto, neto = resultado_r(1, 100.0, 99.0, 102.0, TAKER)
    assert bruto == 2.0
    assert neto == pytest.approx(1.899 / 1.0995)


def test_deslizamiento_siempre_en_contra():
    # Venta a 100 con 1 % de deslizamiento: vende a 99 y recompra a 101 si sale a 100.
    _, neto = resultado_r(-1, 100.0, 110.0, 100.0, CostesBinance(0.0, 0.01))
    riesgo = 110 * 1.01 - 99  # Recompra en el stop, con deslizamiento.
    assert neto == pytest.approx(-(101 - 99) / riesgo)


def test_funding_positivo_lo_paga_el_comprador_y_lo_cobra_el_vendedor():
    _, compra = resultado_r(1, 100.0, 90.0, 100.0, SIN, funding=0.001)
    _, venta = resultado_r(-1, 100.0, 110.0, 100.0, SIN, funding=0.001)
    assert compra == pytest.approx(-0.1 / 10)
    assert venta == pytest.approx(0.1 / 10)


def test_stop_mal_puesto():
    with pytest.raises(ValueError):
        resultado_r(1, 100.0, 100.0, 101.0, SIN)
    with pytest.raises(ValueError):
        resultado_r(1, 100.0, 101.0, 102.0, SIN)
    with pytest.raises(ValueError):
        resultado_r(-1, 100.0, 99.0, 98.0, SIN)


def test_tabla_de_funding_cuenta_los_cobros_dentro_de_la_operacion():
    tabla = TablaFunding([Funding(0, 0.1), Funding(28800, 0.2), Funding(57600, -0.05)])
    assert tabla.suma(0, 28800) == pytest.approx(0.2)  # El de la apertura no; el del cierre sí.
    assert tabla.suma(-1, 57600) == pytest.approx(0.25)
    assert tabla.suma(1, 28799) == 0.0
    assert tabla.suma(28800, 10**9) == pytest.approx(-0.05)
    assert tabla.hay_datos(0, 10) and not tabla.hay_datos(1, 10)

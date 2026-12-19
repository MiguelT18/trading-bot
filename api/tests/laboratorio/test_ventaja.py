"""Pruebas del test de ventaja (E1.9)."""

import random

import pytest
from zentora.laboratorio.ventaja import (
    Minuto,
    observar,
    p_dos_proporciones,
    tablas,
    wilson,
)

from tests.analisis.test_senales import mercado_aleatorio
from tests.ayudas import PARAMETROS

PARAMETROS_V = {**PARAMETROS, "velas_rango": 20}


def test_intervalo_de_wilson():
    bajo, alto = wilson(50, 100)
    assert (round(bajo, 3), round(alto, 3)) == (0.404, 0.596)
    assert wilson(0, 100)[0] == pytest.approx(0.0, abs=1e-9)
    assert wilson(100, 100)[1] == pytest.approx(1.0, abs=1e-9)
    assert wilson(0, 0) == (0.0, 1.0)


def test_valor_p_de_dos_proporciones():
    assert p_dos_proporciones(100, 1000, 100, 1000) == pytest.approx(1.0)
    assert p_dos_proporciones(300, 1000, 100, 1000) < 1e-10
    assert p_dos_proporciones(1, 0, 5, 10) == 1.0  # Sin datos no hay evidencia.
    assert p_dos_proporciones(0, 10, 0, 10) == 1.0  # Varianza cero.


def sintetico(tasa_barrida_reciente, semilla=3, n=30000):
    """Minutos al azar con un 10 % de spikes, salvo tras una barrida reciente."""
    azar = random.Random(semilla)
    minutos = []
    for _ in range(n):
        desde_barrida = azar.choice([None, 5, 30, 100, 400])
        tasa = tasa_barrida_reciente if desde_barrida == 5 else 0.10
        minutos.append(Minuto(azar.uniform(0, 12), desde_barrida, azar.randrange(0, 60), azar.random() < tasa))
    return minutos


def test_detecta_un_cambio_real_y_no_marca_el_azar():
    filas = tablas(sintetico(0.18))
    # Los tramos vecinos también pueden marcarse por contraste: el «resto» incluye al que cambia.
    # El que cambia de verdad es el de menor valor p.
    assert min(filas, key=lambda f: f.p).tramo == "barrida hace 0-15 min"
    assert {f.tramo for f in filas if f.cambia} >= {"barrida hace 0-15 min"}
    # Sin cambio de verdad, ningún tramo se marca (con la corrección por comparaciones).
    assert not any(f.cambia for f in tablas(sintetico(0.10)))


def test_la_tasa_y_el_resto_de_cada_tramo():
    filas = {f.tramo: f for f in tablas(sintetico(0.10))}
    fila = filas["barrida hace 0-15 min"]
    assert fila.n == fila.spikes / fila.tasa
    assert fila.bajo < fila.tasa < fila.alto
    assert abs(fila.tasa - fila.tasa_resto) < 0.02


def con_spikes(minutos):
    """Una vela alcista enorme cada 37 minutos, para que haya spikes que medir."""
    return [
        v._replace(high=v.high + 40, close=v.high + 38) if i % 37 == 36 else v
        for i, v in enumerate(minutos)
    ]


def test_observar_no_mira_el_futuro_ni_pasa_del_limite():
    minutos = con_spikes(mercado_aleatorio(6000))
    limite = minutos[3500].epoch
    completo = observar(minutos, PARAMETROS_V, 0, limite)
    # Con los datos cortados justo en el límite sale lo mismo: nada de lo posterior se usa.
    cortado = observar(minutos[:3501], PARAMETROS_V, 0, limite)
    assert completo == cortado
    # Una fila por cada vela con rango típico y siguiente vela antes del límite.
    assert len(completo) == 3500 - 1 - PARAMETROS_V["velas_rango"]
    assert any(m.spike_siguiente for m in completo)
    assert any(m.cercania is not None for m in completo)
    assert any(m.desde_barrida is not None for m in completo)
    # Las velas desde el último spike coinciden con las posiciones de los spikes inyectados.
    ventana = PARAMETROS_V["velas_rango"]
    for k, fila in enumerate(completo):
        i = ventana + k
        previos = [j for j in range(36, i + 1, 37)]
        esperado = i - previos[-1] if previos else None
        assert fila.desde_spike == esperado, (i, fila.desde_spike, esperado)
        assert fila.spike_siguiente == ((i + 1) % 37 == 36)

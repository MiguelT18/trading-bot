"""Pruebas de las señales: no pueden usar información posterior."""

import random

from src.estrategia.estructura import SerieTendencia
from src.estrategia.senales import Mercado, generar
from tests.ayudas import PARAMETROS, plana, serie


def mercado_aleatorio(cantidad, semilla=7):
    azar = random.Random(semilla)
    precio, barras = 1000.0, []
    for _ in range(cantidad):
        cierre = precio + azar.uniform(-1, 1)
        barras.append((precio, max(precio, cierre) + azar.random(),
                       min(precio, cierre) - azar.random(), cierre))
        precio = cierre
    return serie(*barras)


def test_las_senales_no_miran_el_futuro():
    """Con los datos cortados, las señales anteriores al corte son las mismas."""
    minutos = mercado_aleatorio(6000)
    diarias = serie(*[plana(1000 + i % 7) for i in range(30)], paso=86400)
    parametros = {**PARAMETROS, "velas_rango": 20}
    completo = Mercado(minutos, diarias, parametros)
    cortado = Mercado(minutos[:4000], diarias, parametros)
    limite = minutos[3800].epoch
    for entrada in ("directa", "pullback"):
        for objetivo in ("liquidez", "2R"):
            esperadas = [s for s in generar(completo, 300, entrada, objetivo) if s.momento < limite]
            obtenidas = [s for s in generar(cortado, 300, entrada, objetivo) if s.momento < limite]
            assert esperadas, (entrada, objetivo)
            assert obtenidas == esperadas
    assert SerieTendencia(minutos[:4000], 60, 3).en(limite) == SerieTendencia(
        minutos, 60, 3
    ).en(limite)

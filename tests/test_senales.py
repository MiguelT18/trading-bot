"""Pruebas de las señales: no pueden usar información posterior."""

import random

from src.estrategia.estructura import SerieTendencia
from src.estrategia.senales import Mercado, entradas_anticipadas, generar, vela_pequena
from tests.ayudas import PARAMETROS, serie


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
    parametros = {**PARAMETROS, "velas_rango": 20}
    completo = Mercado(minutos, parametros)
    cortado = Mercado(minutos[:4000], parametros)
    limite = minutos[3800].epoch
    for entrada in ("directa", "pullback", "anticipada"):
        for objetivo in ("liquidez", "2R"):
            esperadas = [s for s in generar(completo, 300, entrada, objetivo) if s.momento < limite]
            obtenidas = [s for s in generar(cortado, 300, entrada, objetivo) if s.momento < limite]
            assert esperadas, (entrada, objetivo)
            assert obtenidas == esperadas
    assert SerieTendencia(minutos[:4000], 60, 3).en(limite) == SerieTendencia(
        minutos, 60, 3
    ).en(limite)


def test_la_vela_pequena_ignora_los_spikes():
    minutos = serie((100, 101, 99, 99.8), (99.8, 110, 99, 109), (109, 109, 108, 108.6))
    assert round(vela_pequena(minutos, 3, 200), 3) == 0.3


def test_la_orden_anticipada_va_tres_velas_pequenas_antes_de_la_zona():
    minutos = mercado_aleatorio(6000)
    parametros = {**PARAMETROS, "velas_rango": 20}
    mercado = Mercado(minutos, parametros)
    halladas = entradas_anticipadas(mercado, 300)
    assert halladas
    for zona, entrada in halladas:
        inicio = mercado.epochs.index(zona.momento)
        orden = zona.nivel + 3 * vela_pequena(minutos, inicio, 200)
        assert entrada.precio <= orden
        assert minutos[entrada.indice].low <= orden < minutos[entrada.indice - 1].close
        assert zona.extremo < zona.nivel  # El stop va bajo el mínimo anterior.


def test_la_tendencia_por_fuerza_solo_usa_velas_cerradas():
    from src.estrategia.medidas import SerieDireccion

    subida = serie(*[(i, i + 1, i, i + 1) for i in range(10)], paso=60)
    serie_ = SerieDireccion(subida, 60, 5, 0.3)
    assert serie_.en(subida[3].epoch + 60) == "sin_tendencia"  # Faltan velas para medir.
    assert serie_.en(subida[9].epoch + 60) == "a_favor"
    assert serie_.en(subida[9].epoch + 59) == serie_.en(subida[8].epoch + 60)  # La vela abierta no cuenta.

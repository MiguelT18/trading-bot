"""Pruebas de la tendencia y el reflejo de precios."""

from zentora.analisis.estructura import invertir, tendencia
from zentora.mercado.velas import Vela

from tests.ayudas import serie


def test_tendencia():
    assert tendencia([1, 2], [0, 1]) == "a_favor"
    assert tendencia([2, 1], [1, 0]) == "en_contra"
    assert tendencia([1, 2], [1, 0]) == "sin_tendencia"


def test_invertir_dos_veces_devuelve_lo_mismo():
    originales = serie((10, 12, 9, 11))
    assert invertir(originales) == [Vela(0, -10, -9, -12, -11)]
    assert invertir(invertir(originales)) == originales

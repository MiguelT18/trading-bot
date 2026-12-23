"""Pruebas de la caché de respuestas del chat."""

from nexa.chat.guardadas import MAXIMAS, VIGENCIA, Guardadas


def test_caduca_y_no_crece_sin_limite():
    ahora = [0.0]
    cache = Guardadas(lambda: ahora[0])
    cache.poner(("a",), {"n": 1})
    assert cache.leer(("a",)) == {"n": 1} and cache.leer(("b",)) is None
    ahora[0] = VIGENCIA
    assert cache.leer(("a",)) is None
    for i in range(MAXIMAS + 1):
        cache.poner((i,), {})
    assert cache.leer((0,)) is None and cache.leer((MAXIMAS,)) == {}

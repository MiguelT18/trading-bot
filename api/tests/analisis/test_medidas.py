"""Pruebas de las medidas de tendencia."""

from zentora.analisis.medidas import direccion, medir

from tests.ayudas import plana, serie


def test_una_subida_recta_es_limpia_y_positiva():
    medidas = medir(serie(*[plana(100 + 2 * i) for i in range(10)]))
    assert medidas.eficiencia == 1
    assert round(medidas.r2, 6) == 1
    assert medidas.fuerza == 18 / (2 * 3)  # Avance 18, rango típico 2, raíz de 9.


def test_un_vaiven_no_avanza():
    medidas = medir(serie(*[plana(100 + i % 2) for i in range(11)]))
    assert medidas.fuerza == 0
    assert medidas.eficiencia == 0


def test_direccion_segun_el_umbral():
    assert direccion(0.3, 0.5) == "lateral"
    assert direccion(0.8, 0.5) == "alcista"
    assert direccion(-0.8, 0.5) == "bajista"

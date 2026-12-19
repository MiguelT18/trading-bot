"""Pruebas de las zonas de liquidez y las barridas."""

from zentora.analisis.liquidez import buscar_barridas

from tests.ayudas import PARAMETROS, plana, serie

# Mínimo de giro en 95 (vela 5) y máximo de giro en 106 (vela 3).
PREVIAS = [plana(100), plana(101), plana(102), (102, 106, 101, 103), plana(101),
           (100, 101, 95, 99), plana(100), plana(101)]


def barridas(*finales):
    return buscar_barridas(serie(*PREVIAS, *finales, paso=300), 300, PARAMETROS)


def test_barrida_perfora_y_cierra_de_vuelta():
    (hallada,) = barridas((100, 101, 94, 99))
    assert (hallada.nivel, hallada.extremo, hallada.toques) == (95, 94, 1)
    assert hallada.momento == 9 * 300
    assert 106 in hallada.objetivos


def test_cerrar_al_otro_lado_no_es_manipulacion():
    assert barridas((100, 101, 93, 94), (94, 101, 93, 99)) == []

"""Pruebas de los límites de riesgo."""

from zentora.riesgo.reglas import Limites, motivo_distancias

from tests.ayudas import REGLAS


def test_limites_de_riesgo():
    limites = Limites(REGLAS)
    assert limites.motivo_rechazo(0, 0.6) == "stop_demasiado_lejos"
    limites.registrar(0, 600, -0.2)
    assert limites.motivo_rechazo(300, 0.2) == "operacion_abierta"
    limites.registrar(700, 800, -0.2)
    limites.registrar(900, 1000, -0.2)
    assert limites.motivo_rechazo(1100, 0.2) == "pausa_por_racha"
    assert limites.motivo_rechazo(1000 + 3600, 0.2) is None


def test_limite_de_perdida_diaria_hasta_el_dia_siguiente():
    limites = Limites({**REGLAS, "perdida_diaria": 0.3, "racha": 99})
    limites.registrar(0, 60, -0.4)
    assert limites.motivo_rechazo(120, 0.2) == "perdida_diaria"
    assert limites.motivo_rechazo(86400, 0.2) is None


def test_mt5_exige_una_distancia_minima_al_stop_y_al_objetivo():
    assert motivo_distancias(1.0, 5.0, 1.173) == "stop_demasiado_cerca"
    assert motivo_distancias(2.0, 1.0, 1.173) == "objetivo_demasiado_cerca"
    assert motivo_distancias(1.173, 1.173, 1.173) is None  # Justo en el mínimo, vale.

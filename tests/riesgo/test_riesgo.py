"""Pruebas de los límites de riesgo."""

import pytest

from nexa.riesgo.reglas import Limites, motivo_distancias, riesgo_usd
from tests.ayudas import REGLAS


def test_limites_de_riesgo():
    limites = Limites(REGLAS, 100)
    assert limites.motivo_rechazo(0, cabe=False) == "stop_demasiado_lejos"
    limites.registrar(0, 600, -0.2)
    assert limites.motivo_rechazo(300, cabe=False) == "operacion_abierta"
    limites.registrar(700, 800, -0.2)
    limites.registrar(900, 1000, -0.2)
    assert limites.motivo_rechazo(1100) == "pausa_por_racha"
    assert limites.motivo_rechazo(1000 + 3600) is None


@pytest.mark.parametrize("perdida, motivo", [(1.9, None), (2.0, "perdida_diaria")])
def test_la_perdida_diaria_es_un_porcentaje_del_saldo_actual(perdida, motivo):
    limites = Limites({**REGLAS, "racha": 99}, 100)
    limites.registrar(0, 60, -perdida)
    assert limites.saldo == pytest.approx(100 - perdida)
    assert limites.motivo_rechazo(120) == motivo  # 2 % de 98,1 son 1,962; de 98, 1,96.
    assert limites.motivo_rechazo(86400) is None


@pytest.mark.parametrize("pct", [0.4, 1.1])
def test_el_riesgo_por_operacion_va_de_medio_al_uno_por_ciento(pct):
    with pytest.raises(ValueError):
        riesgo_usd(REGLAS, 100, pct)
    assert (riesgo_usd(REGLAS, 100), riesgo_usd(REGLAS, 100, 1.0)) == (0.5, 1.0)


def test_mt5_exige_una_distancia_minima_al_stop_y_al_objetivo():
    assert motivo_distancias(1.0, 5.0, 1.173) == "stop_demasiado_cerca"
    assert motivo_distancias(2.0, 1.0, 1.173) == "objetivo_demasiado_cerca"
    assert motivo_distancias(1.173, 1.173, 1.173) is None  # Justo en el mínimo, vale.

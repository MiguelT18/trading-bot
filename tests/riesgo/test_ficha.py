"""Pruebas de la ficha de riesgo, con casos calculados a mano."""

import pytest

from nexa.riesgo.ficha import calcular

CONFIG = {
    "riesgo": {"perdida_maxima_stop": 2},
    "mt5": {
        "simbolos": {
            "BOOM500": {
                "contrato": 1, "digitos": 3, "lote_minimo": 0.2, "lote_paso": 0.01,
                "lote_maximo": 190, "spread_visto": 0.5, "niveles_stop_puntos": 1000,
                "swap_largo": -36.5, "swap_dias": [1] * 7,
            }
        }
    },
}


def ficha(**cambios):
    datos = {"entrada": 1000.0, "stop": 995.0, "objetivo": 1010.0, "lote": 0.2} | cambios
    return calcular(CONFIG, "BOOM500", **datos)


def test_compra_calculada_a_mano():
    f = ficha()
    # Pérdida: (5 + 0,5) × 0,2 = 1,10. Ganancia: (10 - 0,5) × 0,2 = 1,90.
    assert (f["direccion"], f["perdida"], f["ganancia"], f["spread"]) == ("compra", 1.1, 1.9, 0.1)
    assert f["relacion"] == pytest.approx(1.73, abs=0.01)
    assert f["swap_noche"] == 0.2  # 0,1 % de 1000 × 0,2.
    assert len(f["avisos"]) == 1  # Solo el del hueco.
    # 2 / 5,5 = 0,3636 -> 0,36 (hacia abajo).
    assert f["lote_maximo_permitido"] == 0.36


def test_venta_en_boom_avisa_de_los_spikes():
    f = ficha(stop=1005.0, objetivo=990.0)
    assert f["direccion"] == "venta" and f["perdida"] == 1.1
    assert any("en contra" in aviso for aviso in f["avisos"])


def test_los_limites_por_operacion_y_por_saldo():
    lejos = ficha(stop=980.0)
    assert any("máximo por operación" in a for a in lejos["avisos"])
    assert lejos["lote_maximo_permitido"] is None  # 2 / 20,5 < 0,2.
    poco = ficha(saldo=50.0)  # 1 % = 0,50.
    assert poco["limite"] == 0.5 and any("1 %" in a for a in poco["avisos"])
    assert poco["lote_maximo_permitido"] is None
    assert ficha(saldo=1000.0)["limite"] == 2


def test_avisa_de_la_distancia_minima_de_mt5():
    avisos = ficha(stop=999.5, objetivo=1000.5)["avisos"]
    assert sum("MT5 lo rechaza" in a for a in avisos) == 2


def test_sin_objetivo_ni_lote():
    f = ficha(objetivo=None, lote=None)
    assert f["ganancia"] is None and f["relacion"] is None and f["lote"] == 0.2


@pytest.mark.parametrize(
    "cambios",
    [{"stop": 1000.0}, {"objetivo": 990.0}, {"lote": 0.1}, {"lote": 0.205},
     {"entrada": float("nan")}, {"saldo": -1.0}, {"stop": float("inf")}],
)
def test_rechaza_lo_que_no_tiene_sentido(cambios):
    with pytest.raises(ValueError):
        ficha(**cambios)


def test_sin_datos_de_mt5_no_calcula():
    with pytest.raises(ValueError, match="CRASH500"):
        calcular(CONFIG, "CRASH500", 1000.0, 1005.0)

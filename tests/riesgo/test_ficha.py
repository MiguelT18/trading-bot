"""Pruebas de la ficha de riesgo, con casos calculados a mano."""

from pathlib import Path

import pytest
import yaml

from nexa.riesgo.ficha import calcular

ORO = {"contrato": 100, "lote_minimo": 0.01, "lote_maximo": 30, "moneda": "USD", "spread": 0.5,
       "punto": 0.01, "swap_largo": -45.0, "swap_corto": 20.0}
INDICE = {"contrato": 1, "lote_minimo": 0.1, "lote_maximo": 750, "moneda": "USD", "spread": 0.5,
          "swap_largo": -36.0, "swap_corto": 18.0}
CONFIG = {"riesgo": {"perdida_maxima_stop": 2}, "mercados": {"ORO": ORO, "INDICE": INDICE}}


def ficha(mercado="ORO", config=CONFIG, **cambios):
    datos = {"entrada": 2000.0, "stop": 1999.0, "objetivo": 2003.0, "lote": 0.01} | cambios
    return calcular(config, mercado, **datos)


def test_compra_calculada_a_mano():
    f = ficha()
    # Una onza. Pérdida: 1 + 0,5. Ganancia: 3 - 0,5. Swap: 45 puntos de 0,01.
    assert (f["direccion"], f["perdida"], f["ganancia"], f["spread"]) == ("compra", 1.5, 2.5, 0.5)
    assert f["relacion"] == pytest.approx(1.67, abs=0.01)
    assert f["swap_noche"] == 0.45
    assert f["lote_maximo_permitido"] == 0.01  # 2 / 150 por lote = 0,0133.
    assert len(f["avisos"]) == 1  # Solo el del hueco.


def test_la_venta_puede_cobrar_swap():
    f = ficha(stop=2001.0, objetivo=1997.0)
    assert f["direccion"] == "venta" and f["perdida"] == 1.5
    assert f["swap_noche"] == -0.2  # Se cobran 20 puntos.


def test_swap_en_porcentaje_anual_de_360_dias():
    f = ficha("INDICE", entrada=1000.0, stop=999.0, objetivo=None, lote=1.0)
    assert f["swap_noche"] == 1.0  # 36 % / 360 = 0,1 % de 1000.
    assert ficha("INDICE", entrada=1000.0, stop=1001.0, objetivo=None, lote=1.0)["swap_noche"] == -0.5


def test_el_cambio_pasa_todo_a_dolares():
    f = ficha(cambio=2.0)
    assert (f["perdida"], f["ganancia"], f["spread"], f["swap_noche"]) == (3.0, 5.0, 1.0, 0.9)
    assert f["lote_maximo_permitido"] is None


def test_los_limites_por_operacion_y_por_saldo():
    lejos = ficha(stop=1990.0)
    assert any("máximo por operación" in a for a in lejos["avisos"])
    assert lejos["lote_maximo_permitido"] is None
    poco = ficha(saldo=50.0)  # 1 % = 0,50.
    assert poco["limite"] == 0.5 and any("1 %" in a for a in poco["avisos"])
    assert ficha(saldo=1000.0)["limite"] == 2


def test_en_el_limite_exacto_no_avisa_y_el_lote_cabe():
    f = ficha(stop=1998.5, objetivo=None)  # (1,5 + 0,5) × 1 = 2 USD.
    assert f["perdida"] == 2.0 and f["lote_maximo_permitido"] == 0.01
    assert not any("Pasa del" in a for a in f["avisos"])


def test_el_lote_permitido_va_en_multiplos_del_minimo_y_no_pasa_del_broker():
    f = ficha("INDICE", entrada=1000.0, stop=999.0, objetivo=None, lote=None)
    assert f["lote"] == 0.1 and f["lote_maximo_permitido"] == 1.3  # 2 / 1,5 = 1,33.
    corto = CONFIG | {"mercados": {"INDICE": INDICE | {"lote_maximo": 0.3}}}
    assert ficha("INDICE", corto, lote=0.1)["lote_maximo_permitido"] == 0.3


@pytest.mark.parametrize(
    "cambios",
    [{"stop": 2000.0}, {"objetivo": 1990.0}, {"lote": 0.001}, {"lote": 0.015}, {"lote": 31.0},
     {"entrada": float("nan")}, {"saldo": -1.0}, {"stop": float("inf")}, {"entrada": float("inf")},
     {"objetivo": float("inf")}, {"objetivo": 2000.0}, {"stop": 2000.0, "objetivo": None},
     {"entrada": 1e308, "objetivo": None, "lote": 30.0}, {"stop": 1999.9999999, "objetivo": 1.7e308}],
)
def test_rechaza_lo_que_no_tiene_sentido(cambios):
    with pytest.raises(ValueError):
        ficha(**cambios)


def test_sin_datos_de_mt5_no_calcula():
    with pytest.raises(ValueError, match="OTRO"):
        ficha("OTRO")


def test_la_configuracion_real_calcula_en_todos_sus_mercados():
    config = yaml.safe_load((Path(__file__).parents[2] / "config.yaml").read_text(encoding="utf-8"))
    assert len(config["mercados"]) == 12
    for nombre in config["mercados"]:
        assert calcular(config, nombre, 100.0, 99.0)["perdida"] >= 0

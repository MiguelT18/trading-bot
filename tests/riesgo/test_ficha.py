"""Pruebas de la ficha de riesgo, con casos calculados a mano."""

from pathlib import Path

import pytest
import yaml

from nexa.riesgo.ficha import calcular, lote_por_riesgo

ORO = {"contrato": 100, "lote_minimo": 0.01, "lote_maximo": 30, "moneda": "USD", "spread": 0.5,
       "punto": 0.01, "swap_largo": -45.0, "swap_corto": 20.0}
INDICE = {"contrato": 1, "lote_minimo": 0.1, "lote_maximo": 750, "moneda": "USD", "spread": 0.5,
          "swap_largo": -36.0, "swap_corto": 18.0}
REGLAS = {"riesgo_por_operacion_pct": 0.5, "perdida_maxima_pct": 1, "perdida_diaria_pct": 2,
          "riesgo_abierto_pct": 3, "riesgo_correlacionado_pct": 1.5, "correlacionados": [["ORO", "PLATA"]]}
CONFIG = {"riesgo": REGLAS, "mercados": {"ORO": ORO, "INDICE": INDICE}}


def ficha(mercado="ORO", config=CONFIG, **cambios):
    datos = {"entrada": 2000.0, "stop": 1999.0, "objetivo": 2003.0, "lote": 0.01} | cambios
    return calcular(config, mercado, **datos)


def test_compra_calculada_a_mano():
    f = ficha()
    # Una onza. Pérdida: 1 + 0,5. Ganancia: 3 - 0,5. Swap: 45 puntos de 0,01.
    assert (f["direccion"], f["perdida"], f["ganancia"], f["spread"]) == ("compra", 1.5, 2.5, 0.5)
    assert f["relacion"] == pytest.approx(1.67, abs=0.01)
    assert f["swap_noche"] == 0.45
    assert (f["limite"], f["lote_maximo_permitido"], f["riesgo_usd"]) == (None, None, None)
    assert "Escribe tu saldo" in f["avisos"][0] and len(f["avisos"]) == 2


def test_la_venta_puede_cobrar_swap():
    f = ficha(stop=2001.0, objetivo=1997.0)
    assert f["direccion"] == "venta" and f["perdida"] == 1.5
    assert f["swap_noche"] == -0.2  # Se cobran 20 puntos.


def test_swap_en_porcentaje_anual_de_360_dias():
    f = ficha("INDICE", entrada=1000.0, stop=999.0, objetivo=None, lote=1.0)
    assert f["swap_noche"] == 1.0  # 36 % / 360 = 0,1 % de 1000.
    assert ficha("INDICE", entrada=1000.0, stop=1001.0, objetivo=None, lote=1.0)["swap_noche"] == -0.5


def test_el_cambio_pasa_todo_a_dolares():
    f = ficha(cambio=2.0, saldo=200)
    assert (f["perdida"], f["ganancia"], f["spread"], f["swap_noche"]) == (3.0, 5.0, 1.0, 0.9)
    assert f["lote_maximo_permitido"] is None


def test_los_limites_son_un_porcentaje_del_saldo_actual():
    # Pérdida: 1,5 USD por 0,01 lotes.
    f = ficha(saldo=200)  # 1 % = 2; 0,5 % = 1.
    assert (f["limite"], f["riesgo_usd"]) == (2.0, 1.0)
    assert f["lote_maximo_permitido"] == 0.01 and f["lote_por_riesgo"] is None
    assert not any("Pasa de" in a for a in f["avisos"])
    assert ficha(saldo=2000)["limite"] == 20.0  # Sin topes en USD.
    poco = ficha(saldo=100)  # 1 % = 1 y 2 % = 2.
    assert poco["lote_maximo_permitido"] is None
    assert any("máximo por operación: 1 %" in a for a in poco["avisos"])
    assert not any("todo un día" in a for a in poco["avisos"])
    assert any("todo un día: 2 %" in a for a in ficha(saldo=50)["avisos"])


def test_recuerda_el_riesgo_abierto_y_el_de_los_que_van_juntos():
    (aviso,) = [a for a in ficha(saldo=1000)["avisos"] if "abierto" in a]
    assert "30.00 USD (3 %" in aviso and "Entre ORO y PLATA, 15.00 USD (1,5 %)" in aviso
    (solo,) = [a for a in ficha("INDICE", saldo=1000, lote=None)["avisos"] if "abierto" in a]
    assert "Entre" not in solo


def test_en_el_limite_exacto_no_avisa_y_el_lote_cabe():
    f = ficha(stop=1998.5, objetivo=None, saldo=200)  # (1,5 + 0,5) × 1 = 2 USD = 1 %.
    assert f["perdida"] == 2.0 and f["lote_maximo_permitido"] == 0.01
    assert not any("Pasa de" in a for a in f["avisos"])


def test_el_lote_permitido_va_en_multiplos_del_minimo_y_no_pasa_del_broker():
    f = ficha("INDICE", entrada=1000.0, stop=999.0, objetivo=None, lote=None, saldo=200)
    assert f["lote"] == 0.1 and f["lote_maximo_permitido"] == 1.3  # 2 / 1,5 = 1,33.
    corto = CONFIG | {"mercados": {"INDICE": INDICE | {"lote_maximo": 0.3}}}
    assert ficha("INDICE", corto, lote=0.1, saldo=200)["lote_maximo_permitido"] == 0.3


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


def test_los_sinteticos_de_la_configuracion_calculan_y_boom_y_crash_avisan():
    config = yaml.safe_load((Path(__file__).parents[2] / "config.yaml").read_text(encoding="utf-8"))
    sinteticos = config["sinteticos"]
    assert len(sinteticos) == 45 and not set(sinteticos) & set(config["mercados"])
    for nombre, datos in sinteticos.items():
        todos = config | {"mercados": sinteticos}
        avisos = calcular(todos, nombre, 1000.0, 999.0)["avisos"]
        assert any("Boom y Crash" in a for a in avisos) == (datos["grupo"] in ("boom", "crash"))


CON_RIESGO = CONFIG


def por_riesgo(saldo, pct=0.5, **cambios):
    # INDICE: pérdida por lote = (9,5 + 0,5) x 1 = 10 USD; lote mínimo y paso 0,1.
    datos = {"entrada": 1000.0, "stop": 990.5, "objetivo": None, "lote": 0.1} | cambios
    return calcular(CON_RIESGO, "INDICE", saldo=saldo, riesgo_pct=pct, **datos)


def test_el_lote_crece_y_baja_con_el_saldo_actual():
    assert [(por_riesgo(s)["lote_por_riesgo"], por_riesgo(s)["riesgo_usd"]) for s in (200, 400, 600)] == [
        (0.1, 1.0), (0.2, 2.0), (0.3, 3.0)
    ]
    assert por_riesgo(400, pct=1.0)["lote_por_riesgo"] == 0.4
    assert por_riesgo(399)["lote_por_riesgo"] == 0.1  # Hacia abajo.
    assert por_riesgo(100)["lote_por_riesgo"] is None  # Ni el mínimo cabe: no se sube.


def test_el_riesgo_no_tiene_tope_en_dolares():
    f = por_riesgo(1_000_000)
    assert (f["riesgo_usd"], f["lote_por_riesgo"]) == (5000.0, 500.0)


def test_sin_porcentaje_usa_el_de_la_configuracion():
    normal = calcular(CON_RIESGO, "INDICE", 1000.0, 990.5, saldo=1000)
    assert normal == por_riesgo(1000)


@pytest.mark.parametrize("saldo, pct", [(None, 0.5), (400, 0.4), (400, 1.1), (400, float("nan"))])
def test_riesgo_no_valido(saldo, pct):
    with pytest.raises(ValueError):
        por_riesgo(saldo, pct)


def test_por_defecto_usa_el_porcentaje_de_la_configuracion():
    assert lote_por_riesgo(CON_RIESGO, INDICE, 10.0, 400) == (0.2, 2.0)
    real = yaml.safe_load((Path(__file__).parents[2] / "config.yaml").read_text(encoding="utf-8"))
    claves = ("riesgo_por_operacion_pct", "perdida_maxima_pct", "perdida_diaria_pct",
              "riesgo_abierto_pct", "riesgo_correlacionado_pct", "correlacionados")
    assert [real["riesgo"][c] for c in claves] == [0.5, 1, 2, 3, 1.5, [["BTCUSD", "ETHUSD"]]]

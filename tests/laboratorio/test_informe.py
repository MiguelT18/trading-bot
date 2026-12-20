"""Pruebas del informe de backtest de principio a fin, con velas inventadas."""

import csv

import pytest

from nexa.analisis.senales import Mercado
from nexa.laboratorio import informe
from tests.analisis.test_filtros import PARAMETROS_FILTROS
from tests.analisis.test_senales import mercado_aleatorio
from tests.ayudas import PARAMETROS, REGLAS

ORO = {"contrato": 1, "lote_minimo": 0.01, "lote_maximo": 1000, "moneda": "USD", "spread": 0.01,
       "swap_largo": 0.0, "swap_corto": 0.0}


def config(saldo=None, pct=0.5):
    backtest = {
        "tramos": {"entrenamiento": ["1970-01-01", "1970-01-03"], "validacion": ["1970-01-03", "1970-01-04"],
                   "reserva": ["1970-01-04", "1970-01-05"]},
        "minimo_operaciones": 1, "repeticiones_azar": 2, "semilla": 1,
    }
    if saldo is not None:
        backtest["saldo_inicial"] = saldo
    return {
        "estrategia": {"filtros": PARAMETROS_FILTROS},
        "backtest": backtest,
        "riesgo": {**REGLAS, "riesgo_por_operacion_pct": pct},
        "mercados": {"XAUUSD": ORO},
    }


@pytest.mark.parametrize("ajustes, falta", [(config(), "saldo_inicial"), (config(-5), "saldo_inicial"),
                                            (config(1000, pct=2), "riesgo_por_operacion_pct")])
def test_el_backtest_pide_el_saldo_y_un_riesgo_dentro_del_rango(tmp_path, ajustes, falta):
    with pytest.raises(SystemExit, match=falta):
        informe.ejecutar(tmp_path, ajustes)


def test_el_informe_dimensiona_cada_operacion_con_el_saldo(tmp_path, monkeypatch, capsys):
    mercado = Mercado(mercado_aleatorio(6000), {**PARAMETROS, "velas_rango": 20})
    monkeypatch.setattr(informe, "cargar_mercados", lambda *_: ({"XAUUSD": mercado}, []))
    informe.ejecutar(tmp_path, config(10_000))
    assert "empezando con 10000.00 USD y arriesgando el 0.5 % del saldo actual" in capsys.readouterr().out
    with (tmp_path / "datos" / "resultados" / "operaciones_backtest.csv").open(encoding="utf-8") as archivo:
        operaciones = list(csv.DictReader(archivo))
    assert operaciones
    for op in operaciones:  # 0,5 % de unos 10 000, redondeando el lote hacia abajo.
        assert 0 < float(op["riesgo_usd"]) < 55

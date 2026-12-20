"""Pruebas del simulador de operaciones."""

import pytest

from nexa.analisis.liquidez import Barrida
from nexa.analisis.senales import Senal
from nexa.laboratorio.informe import a_favor
from nexa.laboratorio.simulador import (
    Costes,
    costes_de_mt5,
    resolver,
    resultado_usd,
    simular,
    swap_usd,
)
from tests.ayudas import REGLAS, serie

COSTES = Costes(
    contrato=1, spread=0, distancia_minima=0, swap_anual=0, swap_dias=(1,) * 7,
    lote_minimo=0.2, lote_paso=0.01, lote_maximo=190,
)

SALDO = 80  # 0,5 % = 0,4 USD: lote 0,2 con el stop a 2 puntos.


def senal(**cambios):
    datos = {
        "momento": 0, "indice": 0, "entrada": 1000.0, "stop": 998.0, "objetivo": 1004.0, "intravela": False,
        "tendencia_1h": "a_favor", "tendencia_15m": "a_favor",
        "barrida": Barrida(0, 999, 1, 998.5, 1, ()), "cambio": None,
    }
    return Senal(**{**datos, **cambios})


def test_si_una_vela_toca_stop_y_objetivo_cuenta_el_stop():
    velas = serie((1000, 1005, 997, 1001))
    assert resolver(velas, senal()) == (60, 998.0, "stop")


def test_un_hueco_por_debajo_del_stop_se_ejecuta_a_peor_precio():
    velas = serie((1000, 1001, 999, 1000), (990, 991, 989, 990))
    assert resolver(velas, senal()) == (120, 990, "stop")


def test_con_pullback_el_maximo_de_la_vela_de_entrada_no_cuenta():
    velas = serie((1002, 1005, 999, 1001), (1001, 1004, 1000, 1003))
    assert resolver(velas, senal(intravela=True)) == (120, 1004.0, "objetivo")


def test_resultado_por_lotes_con_spread():
    # 4 puntos de precio, 1 USD por punto y lote, lote 0,2: 0,8 USD.
    assert resultado_usd(1000, 1004, 0.2, COSTES) == (pytest.approx(0.8), 0)
    con_spread = COSTES._replace(spread=0.54)
    resultado, gastos = resultado_usd(1000, 1004, 0.2, con_spread)
    assert resultado == pytest.approx(0.8 - 0.108)
    assert gastos == pytest.approx(0.108)
    # Sin tope de pérdida del stake: con lotes se pierde lo que marque el precio.
    assert resultado_usd(1000, 900, 0.2, COSTES)[0] == pytest.approx(-20)
    # En una venta simulada los precios van reflejados: si el precio real baja, la venta gana.
    assert resultado_usd(-1000, -996, 0.2, COSTES)[0] == pytest.approx(0.8)


def test_el_swap_cuenta_las_noches_abiertas():
    costes = COSTES._replace(swap_anual=0.23)
    dia = 86400
    assert swap_usd(6000, 0, dia - 1, 0.2, costes) == 0  # No cruza la medianoche.
    una_noche = swap_usd(6000, 0, dia, 0.2, costes)
    assert una_noche == pytest.approx(0.23 / 365 * 6000 * 0.2)
    assert swap_usd(6000, 0, 3 * dia, 0.2, costes) == pytest.approx(3 * una_noche)
    # Sin cobro en las noches con peso cero: el día 1 de 1970 fue jueves (índice 4).
    sin_jueves = costes._replace(swap_dias=(1, 1, 1, 1, 0, 1, 1))
    assert swap_usd(6000, 0, dia, 0.2, sin_jueves) == 0


def test_los_costes_se_leen_de_config_y_falta_un_simbolo():
    oro = {"contrato": 100, "lote_minimo": 0.01, "lote_maximo": 30, "moneda": "USD", "spread": 0.16,
           "punto": 0.01, "swap_largo": -45.0, "swap_corto": 20.0}
    indice = oro | {"contrato": 1, "swap_largo": -36.0, "swap_corto": 18.0}
    del indice["punto"]
    config = {"mercados": {"ORO": oro, "INDICE": indice, "YEN": oro | {"moneda": "JPY"}}}
    leidos = costes_de_mt5(config, ["ORO", "INDICE"])
    # En puntos: 0,45 de precio por noche. En porcentaje: 36 % de 360 días.
    assert swap_usd(2000, 0, 86400, 0.01, leidos["ORO"]) == pytest.approx(0.45)
    assert swap_usd(1000, 0, 86400, 1.0, leidos["INDICE"]) == pytest.approx(1.0)
    venta = costes_de_mt5(config, ["ORO"], ventas=["ORO"])["ORO"]
    assert swap_usd(-2000, 0, 86400, 0.01, venta) == pytest.approx(-0.2)  # Se cobra.
    for mal in ("YEN", "OTRO"):
        with pytest.raises(SystemExit):
            costes_de_mt5(config, [mal])


def test_el_lote_sigue_al_saldo_actual():
    velas = serie((1000, 1005, 999, 1001), (1001, 1002, 997, 998), (1000, 1005, 999, 1001))
    pierde = senal(momento=60, indice=1, entrada=1000.0, stop=998.0, objetivo=1008.0)
    despues = senal(momento=120, indice=2)
    (ganada, perdida, tercera), _ = simular(
        [("A", senal()), ("A", pierde), ("A", despues)], {"A": velas}, {"A": COSTES}, REGLAS, 4000
    )
    # 0,5 % de 4000 = 20 USD y 2 por lote: 10 lotes; al ganar 40 sube y al perder baja.
    assert (ganada.lote, ganada.riesgo) == (10, pytest.approx(20))
    assert perdida.lote == pytest.approx(10.1) and tercera.lote == pytest.approx(10.04)


def test_el_lote_se_redondea_hacia_abajo_y_no_pasa_del_broker():
    velas = serie((1000, 1005, 999, 1001))
    (op,), _ = simular([("A", senal())], {"A": velas}, {"A": COSTES}, REGLAS, 110)  # 0,55 / 2 = 0,275.
    assert op.lote == pytest.approx(0.27)
    (tope,), _ = simular([("A", senal())], {"A": velas}, {"A": COSTES}, REGLAS, 10_000_000)
    assert tope.lote == 190


def test_simular_cuenta_los_descartes():
    velas = serie((1000, 1005, 999, 1001), (1001, 1002, 1000, 1001))
    lejos = senal(stop=900.0)
    operaciones, descartes = simular(
        [("XAUUSD", lejos), ("XAUUSD", senal()), ("XAUUSD", senal())],
        {"XAUUSD": velas}, {"XAUUSD": COSTES}, REGLAS, SALDO,
    )
    assert len(operaciones) == 1
    assert descartes == {"stop_demasiado_lejos": 1, "operacion_abierta": 1}


def test_mt5_rechaza_stop_o_take_profit_demasiado_cerca():
    costes = COSTES._replace(distancia_minima=1.173)
    velas = serie((1000, 1005, 999, 1001))
    cerca = senal(stop=999.5)  # A 0,5 del precio: menos que el mínimo.
    operaciones, descartes = simular(
        [("XAUUSD", cerca)], {"XAUUSD": velas}, {"XAUUSD": costes}, REGLAS, SALDO
    )
    assert operaciones == []
    assert descartes["stop_demasiado_cerca"] == 1


def test_el_filtro_de_alineacion_exige_1h_y_15m():
    base = senal()
    contraria = base._replace(tendencia_15m="en_contra")
    assert a_favor(base, "1H y 15m")
    assert a_favor(contraria, "1H")
    assert not a_favor(contraria, "1H y 15m")
    assert a_favor(contraria._replace(tendencia_1h="en_contra"), "ninguno")

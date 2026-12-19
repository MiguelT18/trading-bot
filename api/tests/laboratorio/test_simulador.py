"""Pruebas del simulador de operaciones."""

import pytest
from zentora.analisis.liquidez import Barrida
from zentora.analisis.senales import Senal
from zentora.laboratorio.informe import a_favor
from zentora.laboratorio.simulador import (
    Costes,
    costes_de_mt5,
    resolver,
    resultado_usd,
    simular,
    swap_usd,
    validar_lote,
)

from tests.ayudas import REGLAS, serie

COSTES = Costes(
    contrato=1, spread=0, distancia_minima=0, swap_anual=0, swap_dias=(1,) * 7,
    lote_minimo=0.2, lote_paso=0.01, lote_maximo=190,
)


def senal(**cambios):
    datos = {
        "momento": 0, "indice": 0, "entrada": 1000.0, "stop": 998.0, "objetivo": 1004.0, "intravela": False,
        "tendencia_1h": "a_favor", "tendencia_15m": "a_favor",
        "barrida": Barrida(0, 999, 1, 998.5, 1, (), False), "cambio": None,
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
    # En Crash los precios van reflejados: si el precio real baja, la venta gana.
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


def test_el_lote_debe_respetar_minimo_maximo_y_paso():
    validar_lote(0.2, COSTES)
    validar_lote(0.27, COSTES)
    for malo in (0.1, 0.205, 191):
        with pytest.raises(ValueError):
            validar_lote(malo, COSTES)


def test_los_costes_se_leen_de_config_y_falta_un_simbolo():
    simbolo = {
        "contrato": 1, "digitos": 3, "lote_minimo": 0.2, "lote_paso": 0.01, "lote_maximo": 190,
        "spread_visto": 0.54, "niveles_stop_puntos": 1173, "swap_largo": -23,
        "swap_dias": [1] * 7,
    }
    leidos = costes_de_mt5({"mt5": {"simbolos": {"BOOM500": simbolo}}}, ["BOOM500"])["BOOM500"]
    assert leidos.distancia_minima == pytest.approx(1.173)
    assert leidos.swap_anual == pytest.approx(0.23)
    with pytest.raises(SystemExit):
        costes_de_mt5({"mt5": {"simbolos": {}}}, ["CRASH500"])


def test_simular_cuenta_los_descartes():
    velas = serie((1000, 1005, 999, 1001), (1001, 1002, 1000, 1001))
    lejos = senal(stop=900.0)
    operaciones, descartes = simular(
        [("BOOM500", senal()), ("BOOM500", lejos)], {"BOOM500": velas}, {"BOOM500": COSTES}, REGLAS
    )
    assert len(operaciones) == 1
    assert descartes["stop_demasiado_lejos"] == 1


def test_mt5_rechaza_stop_o_take_profit_demasiado_cerca():
    costes = COSTES._replace(distancia_minima=1.173)
    velas = serie((1000, 1005, 999, 1001))
    cerca = senal(stop=999.5)  # A 0,5 del precio: menos que el mínimo.
    operaciones, descartes = simular(
        [("BOOM500", cerca)], {"BOOM500": velas}, {"BOOM500": costes}, REGLAS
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

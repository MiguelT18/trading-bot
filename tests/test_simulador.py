"""Pruebas del simulador de operaciones."""

from src.backtest.informe import a_favor
from src.backtest.simulador import Costes, resolver, resultado_usd, simular
from src.estrategia.liquidez import Barrida
from src.estrategia.senales import Senal
from tests.ayudas import REGLAS, serie

COSTES = Costes(multiplicador=100, comision=0)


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


def test_resultado_con_multiplicador_y_perdida_maxima():
    assert round(resultado_usd(1000, 1004, 1, COSTES), 4) == 0.4
    assert resultado_usd(1000, 900, 1, COSTES) == -1
    # En Crash los precios van reflejados: si el precio real baja, la venta gana.
    assert round(resultado_usd(-1000, -996, 1, COSTES), 4) == 0.4


def test_simular_cuenta_los_descartes():
    velas = serie((1000, 1005, 999, 1001), (1001, 1002, 1000, 1001))
    lejos = senal(stop=900.0)
    operaciones, descartes = simular(
        [("BOOM500", senal()), ("BOOM500", lejos)], {"BOOM500": velas}, {"BOOM500": COSTES}, REGLAS
    )
    assert len(operaciones) == 1
    assert descartes["stop_demasiado_lejos"] == 1


def test_deriv_rechaza_stop_o_take_profit_demasiado_pequenos():
    reglas = {**REGLAS, "stop_minimo_usd": 0.10, "objetivo_minimo_usd": 0.10}
    velas = serie((1000, 1005, 999, 1001))
    cerca = senal(stop=999.5)
    operaciones, descartes = simular(
        [("BOOM500", cerca)], {"BOOM500": velas}, {"BOOM500": COSTES}, reglas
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

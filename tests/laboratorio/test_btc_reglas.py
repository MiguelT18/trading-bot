"""Pruebas de las reglas de BTC en 1H y 4H (E8.4), con velas inventadas."""

from itertools import pairwise

import pytest

from nexa.analisis.liquidez import Barrida, Estado
from nexa.laboratorio import btc_reglas as reglas
from nexa.laboratorio.btc_reglas import Operacion, Resultado, Variante, Ventana
from nexa.laboratorio.costes_binance import CostesBinance, TablaFunding
from nexa.laboratorio.tramos import a_epoch
from nexa.mercado.binance import Funding
from nexa.mercado.velas import Vela

G = 300
TF = 3600  # 12 velas de 5m.
SIN = CostesBinance(0.0, 0.0)
NADA = TablaFunding([])
V = Variante("1H", "giro", 1)


def plana(n, precio=1000.0, inicio=0):
    return [Vela(inicio + i * G, precio, precio + 1, precio - 1, precio) for i in range(n)]


def estado(momento, rango=10.0, barrida=False, zonas=()):
    hecho = Barrida(momento, 0.0, 2, 0.0, rango, (), False) if barrida else None
    return Estado(momento, hecho, [list(z) for z in zonas], [], (), rango, False)


def tabla_de(datos, estados, desde=0, hasta=10**9, velas_maximas=2, stops=(1,), funding=NADA, costes=SIN):
    return reglas.resultados(datos, estados, TF, costes, funding, desde, hasta, G, stops, 2, velas_maximas)


def test_sin_tocar_nada_sale_al_tiempo_con_cero():
    tabla = tabla_de(plana(100), [estado(TF)])
    compra, venta = tabla[(TF, 1, 1)], tabla[(TF, -1, 1)]
    assert compra.r_bruto == venta.r_bruto == 0 and not compra.objetivo
    assert compra.salida == TF + 2 * TF  # 24 velas de 5m después.


def test_objetivo_a_dos_r_y_stop_al_contrario():
    datos = plana(14)
    datos.append(Vela(14 * G, 1000, 1025, 999, 1020))  # Sube 25: toca el objetivo de la compra (+20).
    datos += plana(50, 1020.0, 15 * G)
    tabla = tabla_de(datos, [estado(TF)])
    assert tabla[(TF, 1, 1)].r_bruto == pytest.approx(2.0) and tabla[(TF, 1, 1)].objetivo
    assert tabla[(TF, -1, 1)].r_bruto == pytest.approx(-1.0) and not tabla[(TF, -1, 1)].objetivo


def test_si_toca_stop_y_objetivo_en_la_misma_vela_cuenta_el_stop():
    datos = plana(14) + [Vela(14 * G, 1000, 1030, 980, 1000)] + plana(50, inicio=15 * G)
    tabla = tabla_de(datos, [estado(TF)])
    assert tabla[(TF, 1, 1)].r_bruto == -1.0 and tabla[(TF, -1, 1)].r_bruto == -1.0


def test_apertura_mas_alla_del_stop_sale_peor():
    datos = plana(14) + [Vela(14 * G, 970, 971, 969, 970)] + plana(50, 970.0, 15 * G)
    assert tabla_de(datos, [estado(TF)])[(TF, 1, 1)].r_bruto == pytest.approx(-3.0)


def test_respeta_el_tramo_los_huecos_y_el_rango():
    datos = plana(100)
    assert tabla_de(datos, [estado(TF)], hasta=TF + 2 * TF - 1) == {}
    assert tabla_de(datos, [estado(TF)], desde=TF + 1) == {}
    assert tabla_de(datos, [estado(TF, rango=None)]) == {}
    con_hueco = plana(20) + plana(50, inicio=30 * G)
    assert tabla_de(con_hueco, [estado(TF)]) == {}


def test_funding_dentro_de_la_operacion():
    tabla = tabla_de(plana(100), [estado(TF)], funding=TablaFunding([Funding(TF + 600, 0.001)]))
    # 0,001 * 1000 = 1 de precio frente a un stop de 10: -0,1 R para la compra.
    assert tabla[(TF, 1, 1)].r_neto == pytest.approx(-0.1)
    assert tabla[(TF, -1, 1)].r_neto == pytest.approx(0.1)


def vela_tf(i, close=1000.0):
    return Vela(i * TF, close, close + 5, close - 5, close)


def test_senales_de_giro_y_continuacion():
    velas = [vela_tf(0), vela_tf(1), vela_tf(2)]
    abajo = [estado(TF, barrida=True), estado(2 * TF), estado(3 * TF, barrida=True)]
    arriba = [estado(TF), estado(2 * TF, barrida=True), estado(3 * TF, barrida=True)]
    assert reglas.senales(velas, abajo, arriba, "giro") == [(TF, 1), (2 * TF, -1)]
    assert reglas.senales(velas, abajo, arriba, "continuacion") == [(TF, -1), (2 * TF, 1)]


def test_senales_de_ruptura():
    velas = [vela_tf(0), vela_tf(1), vela_tf(2)]
    # Zonas de máximos reflejadas: -1005 es un máximo en 1005, a 0,5 rangos por encima de 1000.
    abajo = [estado(TF), estado(2 * TF, zonas=[(995.0, 2, 0, 1)]), estado(3 * TF, zonas=[(995.0, 2, 0, 1)])]
    arriba = [estado(TF, zonas=[(-1005.0, 2, 0, 1)]), estado(2 * TF, zonas=[(-1020.0, 2, 0, 1)]),
              estado(3 * TF, zonas=[(-1005.0, 2, 0, 1)])]
    assert reglas.senales(velas, abajo, arriba, "ruptura") == [(TF, 1), (2 * TF, -1)]
    with pytest.raises(ValueError):
        reglas.senales(velas, abajo, arriba, "otra")


def test_una_operacion_a_la_vez():
    tabla = {
        (0, 1, 1): Resultado(500, 1.0, 1.0, True),
        (300, 1, 1): Resultado(800, -1.0, -1.0, False),
        (500, -1, 1): Resultado(900, 0.5, 0.5, False),
    }
    ops = reglas.operar([(0, 1), (300, 1), (500, -1), (700, 1)], tabla, V)
    assert [(o.epoch, o.lado) for o in ops] == [(0, 1), (500, -1)]


def test_ventanas_del_walk_forward():
    lista = reglas.ventanas(a_epoch("2021-01-01"), a_epoch("2025-07-01"))
    assert len(lista) == 18
    assert lista[0] == Ventana(a_epoch("2020-01-01"), a_epoch("2021-01-01"), a_epoch("2021-04-01"))
    assert lista[-1].probar_hasta == a_epoch("2025-07-01")
    assert all(a.probar_hasta == b.probar_desde for a, b in pairwise(lista))


def op(epoch, salida, r, variante=V, lado=1):
    return Operacion(epoch, salida, lado, r, r, r > 0, variante)


def test_elegir_solo_con_operaciones_cerradas_suficientes_y_positivas():
    ventana = Ventana(0, 1000, 2000)
    buena, abierta, negativa = Variante("1H", "giro", 1), Variante("1H", "giro", 2), Variante("4H", "giro", 1)
    datos = {
        buena: [op(i, i + 1, 0.1, buena) for i in range(20)],
        abierta: [op(i, i + 1, 0.5, abierta) for i in range(19)] + [op(999, 1500, 5.0, abierta)],
        negativa: [op(i, i + 1, -0.2, negativa) for i in range(30)],
    }
    assert reglas.elegir(datos, ventana, minimo=20) == buena
    assert reglas.elegir({negativa: datos[negativa]}, ventana, minimo=20) is None
    pasos = reglas.caminar({buena: datos[buena] + [op(1500, 1600, 1.0, buena), op(2000, 2100, 9.0, buena)]}, [ventana])
    assert [o.epoch for o in pasos[0][2]] == [1500]


def test_caida_maxima():
    ops = [op(0, 1, 2.0), op(1, 2, -1.0), op(2, 3, -2.0), op(3, 4, 4.0), op(4, 5, -1.0)]
    assert reglas.caida_maxima(ops) == 3.0
    assert reglas.caida_maxima([op(0, 1, -1.0)]) == 1.0


def test_azar_sale_de_la_misma_ventana_sentido_y_stop():
    ventanas = [Ventana(0, 0, 1000), Ventana(0, 1000, 2000)]
    tabla = {
        (100, 1, 1): Resultado(0, 0, 1.0, False),
        (200, -1, 1): Resultado(0, 0, -5.0, False),
        (1100, 1, 1): Resultado(0, 0, 7.0, False),
        (300, 1, 2): Resultado(0, 0, 9.0, False),
    }
    series = reglas.series_azar([op(500, 600, 0.0)], {"1H": tabla}, ventanas, repeticiones=20)
    assert series == [1.0] * 20


def test_medir_y_criterio():
    ops = [op(i * 86400, i * 86400 + 1, 1.0 if i % 2 else -0.5) for i in range(200)]
    m = reglas.medir(ops, azar=[0.0] * 99 + [1.0])
    assert m.n == 200 and m.total == pytest.approx(50) and m.r_neto == pytest.approx(0.25)
    assert m.caida == pytest.approx(0.5) and m.supera_azar == 99.0 and m.limite > 0
    config = {"backtest": {"supera_azar_pct": 95, "supera_azar_pct_muchas_variantes": 99,
                           "variantes_para_umbral_alto": 20, "minimo_operaciones_fuera": 100,
                           "caida_maxima_r": 20, "factor_recuperacion_minimo": 1}}
    assert all(ok for _, ok in reglas.criterio(m, config, 12))
    con_muchas = dict(reglas.criterio(m._replace(supera_azar=97.0), config, 21))
    assert not con_muchas["supera al 99 % de las series al azar"]
    assert reglas.medir([], []).n == 0


def test_doce_variantes():
    assert len(reglas.variantes()) == 12

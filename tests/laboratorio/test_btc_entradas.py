"""Pruebas de las entradas anticipada y pullback en BTC (E8.4-b), con velas inventadas."""

import pytest

from nexa.analisis.liquidez import Barrida, Estado
from nexa.laboratorio import btc_entradas as entradas
from nexa.laboratorio.btc_entradas import Operacion, Orden, Variante
from nexa.laboratorio.btc_reglas import Ventana
from nexa.laboratorio.costes_binance import CostesBinance, TablaFunding
from nexa.mercado.velas import Vela

G = 300
TF = 3600
V = Variante("1H", "anticipada", "2R")
PARAMETROS = {
    "ventana_vela_pequena": 200, "tolerancia_iguales": 0.25, "velas_antes": 3,
    "margen_stop": 0.1, "objetivo_r": 2, "retroceso": 0.5,
}
SIN = CostesBinance(0.0, 0.0)
NADA = TablaFunding([])


def velas(*ohlc):
    return [Vela(i * G, *v) for i, v in enumerate(ohlc)]


def estado(momento, zonas=(), minimos=(), maximos=(), rango=10.0, barrida=None):
    return Estado(momento, barrida, [list(z) for z in zonas], list(minimos), tuple(maximos), rango, False)


def test_anticipada_entra_tres_velas_pequenas_antes_de_la_zona_y_una_sola_vez():
    # 12 velas bajistas de cuerpo 1 antes de la hora; la zona está en 100, la orden en 103.
    datos = velas(*[(111, 112, 109, 110)] * 12, (110, 110, 104, 105), (105, 106, 102, 104), (104, 105, 102, 103))
    epochs = [v.epoch for v in datos]
    zona = [(100.0, 1, 0, 7)]
    estados = [estado(TF, zona, minimos=[90.0, 100.0], maximos=[130.0]), estado(2 * TF, zona, minimos=[90.0])]
    (orden,) = entradas.anticipadas(datos, epochs, estados, TF, PARAMETROS, "2R")
    assert orden == Orden(13, 103.0, 89.0, 131.0, 10.0)
    (liquidez,) = entradas.anticipadas(datos, epochs, estados, TF, PARAMETROS, "liquidez")
    assert liquidez.objetivo == 130.0
    sin_giro = [estado(TF, zona, minimos=[100.0])]
    assert entradas.anticipadas(datos, epochs, sin_giro, TF, PARAMETROS, "2R") == []


def test_pullback_espera_cambio_de_caracter_y_retroceso():
    barrida = Barrida(TF, 100.0, 1, 98.0, 10.0, (140.0,), False)
    datos = velas(*[(100, 101, 99, 100)] * 12, (100, 106, 100, 105), (105, 110, 104, 108), (108, 108, 103, 104))
    epochs = [v.epoch for v in datos]
    menores = ([0], [103.0])  # Máximo menor conocido en 103.
    args = (datos, epochs, [estado(TF, barrida=barrida)], TF, PARAMETROS)
    (orden,) = entradas.pullbacks(*args, "2R", menores)
    # Impulso 98-110, retroceso 50 % = 104; stop 98 - 1 = 97.
    assert orden == Orden(14, 104.0, 97.0, 118.0, 10.0)
    assert entradas.pullbacks(*args, "liquidez", menores)[0].objetivo == 140.0
    assert entradas.pullbacks(*args, "2R", ([0], [200.0])) == []  # Sin cambio de carácter.


def test_salida_la_vela_de_entrada_no_da_el_objetivo():
    orden = Orden(0, 100.0, 90.0, 120.0, 10.0)
    datos = velas((105, 125, 99, 101), (101, 102, 100, 101), (101, 121, 100, 110))
    assert entradas.salir(datos, orden, 3, 10**9, G) == (3 * G, 120.0, True)
    assert entradas.salir(datos, orden, 3, 10**9, G, a_mercado=True) == (G, 120.0, True)
    assert entradas.salir(datos, orden, 2, 10**9, G) == (2 * G, 101.0, False)
    assert entradas.salir(datos, orden, 3, 3 * G - 1, G) is None  # No cabe en el tramo.
    assert entradas.salir(datos, orden, 4, 10**9, G) is None
    baja = velas((105, 106, 85, 95), (95, 96, 94, 95))
    assert entradas.salir(baja, orden, 2, 10**9, G) == (G, 90.0, False)  # Stop, al precio del stop.
    hueco = velas((101, 102, 100, 101), (80, 81, 79, 80))
    assert entradas.salir(hueco, orden, 2, 10**9, G) == (2 * G, 80, False)


def test_venta_reflejada_y_una_operacion_a_la_vez():
    reflejo = velas((-105, -99, -106, -101), (-101, -100, -102, -101), (-101, -79, -102, -80), (-80, -79, -81, -80))
    orden = Orden(0, -100.0, -110.0, -80.0, 5.0)
    otra = Orden(1, -101.0, -111.0, -81.0, 5.0)
    ops = entradas.operar([(-1, orden), (-1, otra)], {-1: reflejo}, V, SIN, NADA, 3, 0, 10**9)
    (op,) = ops
    assert op.lado == -1 and op.r_bruto == pytest.approx(2.0) and op.objetivo
    assert (op.stop_rangos, op.meta_rangos) == (2.0, 4.0)


def test_la_seleccion_no_solapa_operaciones():
    def op(epoch, salida):
        return Operacion(epoch, salida, 1, 0, 0, False, V, 1, 2)

    assert [o.epoch for o in entradas.sin_solaparse([op(0, 100), op(50, 60), op(100, 120)])] == [0, 100]


def test_azar_repite_las_distancias_en_rangos():
    datos = velas(*[(100, 125, 99, 100)] * 40)  # Cada vela llega a +25 sin bajar de 99.
    op = Operacion(0, G, 1, 0, 0, True, V, 1.0, 2.0)
    series = entradas.series_azar(
        [op], {1: datos}, {"1H": [(G, 10.0)]}, [Ventana(0, 0, 10**9)], SIN, NADA, 10**9 + 10**6,
        repeticiones=5,
    )
    # Con 1H hacen falta 288 velas: no cabe ninguna alternativa y se repite la propia.
    assert series == [0] * 5
    largas = velas(*[(100, 125, 99, 100)] * 400)
    series = entradas.series_azar(
        [op], {1: largas}, {"1H": [(G, 10.0)]}, [Ventana(0, 0, 10**9)], SIN, NADA, 10**9, repeticiones=5
    )
    assert series == [pytest.approx(2.0)] * 5


def test_ocho_variantes_y_el_umbral_sube_al_99():
    assert len(entradas.variantes()) == 8
    assert entradas.VARIANTES_ANTERIORES + len(entradas.variantes()) == 60

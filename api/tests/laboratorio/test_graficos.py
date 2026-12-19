"""Pruebas de la página de gráficos."""

from zentora.analisis.liquidez import Barrida
from zentora.analisis.senales import Senal
from zentora.laboratorio import graficos
from zentora.laboratorio.simulador import Operacion
from zentora.mercado.velas import Vela


def test_pagina_de_una_venta_con_precios_reales():
    minutos = [Vela(i * 60, 1000, 1002, 998, 1001) for i in range(600)]
    # En las ventas la señal va con los precios reflejados (negativos).
    barrida = Barrida(18000, -1003.0, 1, -1004.0, 2, (), False)
    senal = Senal(18000, 300, -1001.0, -1005.0, -995.0, False, "a_favor", "a_favor", barrida, None)
    operacion = Operacion("CRASH500", senal, 19200, -995.0, "objetivo", 0.5)

    dibujo = graficos.graficos_operacion(minutos, operacion, 1800)
    html = graficos.pagina([("### CRASH500 · VENTA\n1. Paso <uno>.", dibujo)], "Prueba")

    assert html.count("<svg") == 2
    for nombre in ("Zona 1003.00", "Entrada 1001.00", "Stop loss 1005.00", "Take profit 995.00"):
        assert nombre in html
    assert "Paso &lt;uno&gt;." in html


def test_el_grafico_admite_otro_alto_y_margen():
    velas = [Vela(i * 60, 1000, 1002, 998, 1001) for i in range(10)]
    assert 'viewBox="0 0 960 360"' in graficos.dibujar(velas, 60, [], [], [])
    ancho = graficos.dibujar(velas, 60, [], [], [], alto=480, margen_derecho=0)
    assert 'viewBox="0 0 960 480"' in ancho
    assert 'x2="960"' in ancho  # La rejilla llega hasta el borde.

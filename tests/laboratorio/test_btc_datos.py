"""Pruebas de los datos que no son precio en BTC (E8.10)."""

import pytest

from nexa.laboratorio import btc_datos
from nexa.laboratorio.btc_datos import Hora, Percentil, Serie
from nexa.laboratorio.costes_binance import CostesBinance
from nexa.mercado import macro
from nexa.mercado.binance import Funding
from nexa.mercado.binance_metricas import Metrica
from nexa.mercado.velas import Vela
from tests.ayudas import PARAMETROS

G = 300
H = 3600
SIN = CostesBinance(0.0, 0.0)


def zigzag(n, base=1000.0):
    resultado = []
    for i in range(n):
        fase = (i // 30) % 2
        precio = base + (i % 30 if fase == 0 else 30 - i % 30)
        resultado.append(Vela(i * G, precio, precio + 2, precio - 2, precio + 0.5))
    return resultado


def metricas(n_horas, interes=lambda t: 100.0):
    return [Metrica(t, interes(t), interes(t) * 1000, 1.0, 1.0 + (t % 7) / 10, 1.0, 1.0 + (t % 5) / 10)
            for t in range(0, n_horas * H, G)]


def observar(datos, lista_metricas, cobros=(), eventos=(), desde=0, hasta=10**9, horizonte=4):
    return btc_datos.observar(datos, lista_metricas, list(cobros), macro.Calendario(list(eventos)),
                              PARAMETROS, SIN, desde, hasta, G, 2, horizonte)


def test_percentil_solo_con_valores_anteriores():
    p = Percentil(ventana=3, minimo=2)
    assert p.siguiente(1.0) is None and p.siguiente(2.0) is None
    assert p.siguiente(3.0) == 1.0  # Mayor que los dos anteriores.
    assert p.siguiente(0.0) == 0.0  # Menor que 1, 2 y 3.
    assert p.siguiente(2.0) == pytest.approx(0.5)  # Ventana [2, 3, 0]: uno por debajo, uno igual, uno por encima.
    assert p.siguiente(None) is None


def test_serie_no_da_valores_viejos_ni_futuros():
    s = Serie([100, 200, 300], [1.0, 2.0, 3.0])
    assert s.en(99, 50) is None and s.en(250, 100) == 2.0 and s.en(250, 10) is None
    assert s.media(100, 300) == 2.5 and s.media(300, 400) is None


def test_serie_salta_las_medidas_vacias():
    lista = [Metrica(0, 1.0, 1.0, None, None, 1.0, 1.0), Metrica(300, 2.0, 2.0, 1.5, 1.5, None, 1.0)]
    assert btc_datos._serie(lista, "ratio_cuentas").en(600, 900) == 1.0
    assert btc_datos._serie(lista, "ratio_top_posiciones").en(200, 900) is None


def test_observar_no_mira_el_futuro():
    datos = zigzag(24 * 12 * 8)
    lista = metricas(24 * 8)
    horas = observar(datos, lista)
    assert horas
    elegida = horas[len(horas) // 2]
    corte = elegida.epoch
    otros_datos = [v if v.epoch < corte else Vela(v.epoch, v.open * 3, v.high * 3, v.low * 3, v.close * 3)
                   for v in datos]
    otras = [m if m.epoch <= corte - btc_datos.RETRASO_METRICAS else m._replace(interes=m.interes * 9, ratio_top_posiciones=9)
             for m in lista]
    nuevas = {h.epoch: h for h in observar(otros_datos, otras)}
    assert nuevas[corte].rasgos == elegida.rasgos


def test_observar_respeta_el_tramo():
    datos = zigzag(24 * 12 * 6)
    hasta = datos[24 * 12 * 4].epoch
    horas = observar(datos, metricas(24 * 6), hasta=hasta)
    assert horas and all(h.epoch + 4 * H <= hasta and h.epoch % H == 0 for h in horas)


def test_rasgos_de_funding_interes_y_macro():
    datos = zigzag(24 * 12 * 6)
    lista = metricas(24 * 6, interes=lambda t: 100.0 + t / H)  # Sube 1 por hora.
    cobros = [Funding(t, 0.0002) for t in range(0, 6 * 24 * H, 8 * H)]
    eventos = [macro.Evento(3 * 24 * H + 2 * H, "ipc")]
    horas = {h.epoch: h for h in observar(datos, lista, cobros, eventos)}
    h = horas[3 * 24 * H]
    assert h.rasgos["funding"] == 0.0002
    visto = (3 * 24 * H - btc_datos.RETRASO_METRICAS) / H
    assert h.rasgos["oi_1h"] == pytest.approx((100 + visto) / (100 + visto - 1) - 1)
    assert h.rasgos["horas_hasta_macro"] == 2.0
    assert btc_datos.dimensiones()[-3][2](h)  # «dato en las próximas 6 h».


def test_sube_y_coste():
    plano = [Vela(i * G, 1000.0, 1001.0, 999.0, 1000.0) for i in range(24 * 12 * 5)]
    i = 24 * 12 * 3  # Una vela que sube mucho justo tras el cierre de las 72 h.
    plano[i] = Vela(i * G, 1000.0, 1010.0, 999.0, 1009.0)
    horas = {h.epoch: h for h in btc_datos.observar(
        plano, metricas(24 * 5), [], macro.Calendario([]), PARAMETROS, CostesBinance(0.001, 0.0), 0, 10**9, G, 2, 4)}
    h = horas[72 * H]
    assert h.sube is True
    assert h.coste_r == pytest.approx(2 * 0.001 * 1000 / (2 * 2))  # Rango típico de 1H: 2.


def hora(epoch, valor, sube):
    return Hora(epoch, {"funding": valor}, sube, 0.1)


def test_tablas_detectan_un_cambio_grande():
    horas = []
    for dia in range(150):
        for k in range(10):
            horas.append(hora(dia * 86400 + k * H, -0.001, k < 8))  # Funding negativo: 80 % sube.
            horas.append(hora(dia * 86400 + (k + 12) * H, 0.0001, k < 5))  # 50 %.
    filas = {(f.dimension, f.tramo): f for f in btc_datos.tablas(horas, repeticiones=50)}
    negativo = filas[("funding", "negativo")]
    assert negativo.cambia and negativo.sube_pct == pytest.approx(80)
    texto = btc_datos.informe(horas, list(filas.values()), {"desde": "a", "hasta": "b"})
    assert "funding" in texto and "cambia" in texto

"""Pruebas del modelo LightGBM de BTC (E8.11)."""

import math

import pytest

from nexa.laboratorio import btc_ia
from nexa.laboratorio.btc_datos import HORA, HORIZONTE, Hora
from nexa.laboratorio.btc_reglas import Ventana
from nexa.mercado.velas import Vela

pytest.importorskip("lightgbm")


def _horas(n: int, inicio: int = 0) -> list[Hora]:
    """La etiqueta depende solo de `señal`: un modelo que aprenda debe acertar casi siempre."""
    lista = []
    for k in range(n):
        senal = 1.0 if (k * 7) % 3 == 0 else -1.0
        lista.append(Hora(inicio + k * HORA, {"señal": senal, "ruido": float(k % 5), "vacio": None}, senal > 0, 0.1))
    return lista


def test_matriz_cambia_none_por_nan():
    fila = btc_ia.matriz(_horas(1), ["señal", "vacio"])[0]
    assert fila[0] == 1.0 and math.isnan(fila[1])


def test_senales_usan_los_dos_umbrales():
    probabilidades = {10: 0.70, 20: 0.50, 30: 0.30, 40: 0.55}
    assert btc_ia.senales(probabilidades, 0.60) == [(10, 1), (30, -1)]
    assert btc_ia.senales(probabilidades, 0.55) == [(10, 1), (30, -1), (40, 1)]


def test_predecir_aprende_y_no_mira_el_futuro():
    horas = _horas(3000)
    corte = horas[2000].epoch
    ventana = Ventana(0, corte, horas[-1].epoch + 1)
    probabilidades, importancia = btc_ia.predecir(horas, [ventana])
    assert set(probabilidades) == {h.epoch for h in horas[2000:]}
    assert btc_ia.acierto(horas, probabilidades) > 95
    assert max(importancia, key=importancia.get) == "señal"
    assert abs(sum(importancia.values()) - 1) < 1e-9


def test_predecir_solo_entrena_con_etiquetas_conocidas(monkeypatch):
    vistas = []

    def entrenar(pasado, columnas):
        vistas.append(max(h.epoch for h in pasado))
        raise StopIteration

    monkeypatch.setattr(btc_ia, "entrenar", entrenar)
    horas = _horas(200)
    corte = horas[100].epoch
    with pytest.raises(StopIteration):
        btc_ia.predecir(horas, [Ventana(0, corte, corte + 10 * HORA)])
    assert vistas[0] + HORIZONTE * HORA <= corte
    assert vistas[0] + (HORIZONTE + 1) * HORA > corte


def test_predecir_salta_ventanas_sin_dos_clases():
    horas = [h._replace(sube=True) for h in _horas(100)]
    probabilidades, _ = btc_ia.predecir(horas, [Ventana(0, horas[50].epoch, horas[-1].epoch + 1)])
    assert probabilidades == {}


def test_puntos_dan_el_cierre_de_cada_hora():
    datos = [Vela(k * 300, 100.0, 101.0 + k % 3, 99.0, 100.0) for k in range(12 * 30)]
    lista = btc_ia.puntos(datos, 14)
    assert lista[0].momento == HORA and lista[1].momento == 2 * HORA
    assert lista[-1].rango and lista[-1].rango > 0

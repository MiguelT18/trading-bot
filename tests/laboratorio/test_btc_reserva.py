"""Pruebas de la evaluación de la reserva de BTC (E8.14), con datos inventados: nunca se abre la real."""

import json

import pytest

from nexa.laboratorio import btc_reserva as reserva
from nexa.laboratorio.btc_tendencia import Control
from nexa.laboratorio.tramos import a_epoch
from nexa.mercado.velas import Vela

CONFIG = {
    "binance": {
        "granularidad": 300, "comision": 0.0005, "deslizamiento": 0.0001,
        "tramos": {
            "entrenamiento": ["2020-01-01", "2024-03-01"],
            "validacion": ["2024-03-01", "2025-07-01"],
            "reserva": ["2025-07-01", "2026-12-01"],
        },
    }
}
FIN = a_epoch("2026-12-01")
BUENA = reserva.Evaluacion(Control(30, 0.01, 0.0, 0.0, 95.0), 20.0, 0.3, 0, 1)


class Fila:
    tasa = 0.0

    def __init__(self, epoch):
        self.epoch = epoch


def test_criterio_en_sus_limites():
    assert all(ok for _, ok in reserva.comprobaciones(BUENA))
    casos = [
        BUENA._replace(control=BUENA.control._replace(n=29)),
        BUENA._replace(control=BUENA.control._replace(senal=0.0)),
        BUENA._replace(control=BUENA.control._replace(supera=94.9)),
        BUENA._replace(caida=20.1),
    ]
    for i, caso in enumerate(casos):
        assert [ok for _, ok in reserva.comprobaciones(caso)] == [j != i for j in range(4)]


def test_el_ensayo_acaba_donde_empieza_la_reserva():
    desde, hasta = reserva.periodo(CONFIG, a_epoch("2020-09-01"), abrir=False)
    assert (desde, hasta) == (a_epoch("2020-10-01"), a_epoch("2025-07-01"))
    assert reserva.periodo(CONFIG, a_epoch("2020-09-01"), abrir=True) == (hasta, FIN)


def test_faltan_datos():
    completa = [Fila(FIN - 300)]
    assert reserva.faltan_datos(completa, completa, completa, FIN, 300) == []
    assert reserva.faltan_datos([Fila(FIN - 301)], [], [Fila(FIN - 86400)], FIN, 300) == [
        "velas", "métricas", "funding",
    ]


@pytest.fixture
def falso(monkeypatch):
    """Sustituye los datos y el cálculo; devuelve los periodos que se piden evaluar."""
    pedidos = []
    series = [Vela(a_epoch("2020-09-01"), 1, 1, 1, 1), Vela(FIN - 300, 1, 1, 1, 1)]
    monkeypatch.setattr(reserva.btc_datos, "cargar_todo", lambda raiz, config: (series, series, series, None))

    def evaluar(*args):
        pedidos.append(args[-2:])
        return BUENA

    monkeypatch.setattr(reserva, "evaluar", evaluar)
    return pedidos


def test_por_defecto_solo_ensaya(tmp_path, falso):
    texto = reserva.ejecutar(tmp_path, CONFIG)
    assert "Ensayo" in texto and falso == [(a_epoch("2020-10-01"), a_epoch("2025-07-01"))]
    assert not (tmp_path / "datos" / "resultados" / reserva.MARCA).exists()


def test_la_reserva_se_abre_una_sola_vez(tmp_path, falso):
    texto = reserva.ejecutar(tmp_path, CONFIG, abrir=True)
    marca = tmp_path / "datos" / "resultados" / reserva.MARCA
    assert "CONFIRMADA" in texto and json.loads(marca.read_text(encoding="utf-8"))["informe"] == texto
    with pytest.raises(SystemExit):
        reserva.ejecutar(tmp_path, CONFIG, abrir=True)
    assert len(falso) == 1


def test_sin_datos_completos_no_se_abre(tmp_path, falso, monkeypatch):
    corta = [Vela(a_epoch("2020-09-01"), 1, 1, 1, 1)]
    monkeypatch.setattr(reserva.btc_datos, "cargar_todo", lambda raiz, config: (corta, corta, corta, None))
    with pytest.raises(SystemExit):
        reserva.ejecutar(tmp_path, CONFIG, abrir=True)
    assert falso == [] and not (tmp_path / "datos" / "resultados" / reserva.MARCA).exists()


def test_evaluar_no_usa_nada_posterior_al_final(monkeypatch):
    vistos = []

    def observar(datos, metricas, cobros, *args):
        vistos.extend(x.epoch for serie in (datos, metricas, cobros) for x in serie)
        return []

    monkeypatch.setattr(reserva.btc_datos, "observar", observar)
    monkeypatch.setattr(reserva.btc_reglas, "resultados", lambda *a, **k: {})
    monkeypatch.setattr(reserva.btc_publico, "puntos", lambda *a: [])
    serie = [Fila(100), Fila(999), Fila(1000), Fila(2000)]
    e = reserva.evaluar(serie, serie, serie, None, CONFIG | {"estrategia": {"velas_rango": 2}}, 0, 1000)
    assert vistos == [100, 999] * 3 and e.control.n == 0

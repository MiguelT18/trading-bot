"""Pruebas de miedo y codicia en BTC (E8.15), con datos inventados."""

import json

import pytest

from nexa.laboratorio import btc_miedo as m
from nexa.mercado.miedo import Indice
from nexa.mercado.velas import Vela

DIA = m.DIA
BUENO = m.Periodo(30, 20, 0.01, 0.3, 20.0, -0.01, 95.0)


def test_senales_desde_la_una_y_con_los_limites():
    indice = [Indice(0, 20), Indice(DIA, 21), Indice(2 * DIA, 79), Indice(3 * DIA, 80)]
    assert m.senales(indice) == [(3600, 1), (3 * DIA + 3600, -1)]


def test_atr_y_direccion_solo_con_dias_anteriores():
    # 16 días de una vela: rango 10 salvo el último, que se dispara y cae.
    datos = [Vela(i * DIA, 100, 105, 95, 101) for i in range(15)] + [Vela(15 * DIA, 100, 500, 50, 60)]
    por_dia = m.dias(datos, DIA)
    assert min(por_dia) == 15 * DIA and por_dia[15 * DIA] == m.Dia(10.0, True)
    assert por_dia[16 * DIA].subio is False and por_dia[16 * DIA].atr > 10


@pytest.mark.parametrize(
    "cambio", [{"supera": 94.9}, {"senal": 0.0}, {"n": 29}, {"caida": 20.1}]
)
def test_cada_condicion_cuenta(cambio):
    assert m.aprueba(BUENO) and not m.aprueba(BUENO._replace(**cambio))


def test_informe():
    assert "NO aprueba" in m.informe(BUENO, None)
    assert "NO aprueba" in m.informe(BUENO, BUENO._replace(n=10))
    assert "Veredicto: APRUEBA" in m.informe(BUENO, BUENO)


def preparar(monkeypatch, tmp_path, resultados):
    pedidos = []

    def evaluar(*args):
        pedidos.append(args[-2:])
        return resultados[len(pedidos) - 1]

    archivo = tmp_path / "datos" / "historico" / "miedo_codicia.csv"
    archivo.parent.mkdir(parents=True)
    archivo.write_text("epoch,valor\n", encoding="utf-8")
    monkeypatch.setattr(m.btc, "cargar", lambda raiz, config: ([], None))
    monkeypatch.setattr(m.btc.binance, "cargar_funding", lambda ruta: [])
    monkeypatch.setattr(m, "evaluar", evaluar)
    return pedidos


CONFIG = {"binance": {"simbolo": "BTCUSDT", "tramos": {
    "entrenamiento": ["2020-01-01", "2024-03-01"], "validacion": ["2024-03-01", "2025-07-01"],
    "reserva": ["2025-07-01", "2026-12-01"],
}}}


def test_sin_aprobar_el_descubrimiento_no_se_confirma(monkeypatch, tmp_path):
    pedidos = preparar(monkeypatch, tmp_path, [BUENO._replace(senal=-0.1)])
    assert "no se mira" in m.ejecutar(tmp_path, CONFIG)
    assert len(pedidos) == 1 and not (tmp_path / "datos" / "resultados" / m.MARCA).exists()


def test_la_confirmacion_se_calcula_una_sola_vez(monkeypatch, tmp_path):
    pedidos = preparar(monkeypatch, tmp_path, [BUENO, BUENO._replace(n=40), BUENO])
    primera = m.ejecutar(tmp_path, CONFIG)
    assert m.ejecutar(tmp_path, CONFIG) == primera and len(pedidos) == 3
    guardada = json.loads((tmp_path / "datos" / "resultados" / m.MARCA).read_text(encoding="utf-8"))
    assert guardada[0] == 40

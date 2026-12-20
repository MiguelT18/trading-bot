"""Pruebas de la evaluación de la reserva de BTC (E8.14), con datos inventados: nunca se abre la real."""

import json

import pytest

from nexa import __main__ as principal
from nexa.laboratorio import btc_reserva as reserva
from nexa.laboratorio.btc_reglas import Operacion
from nexa.laboratorio.btc_tendencia import Control
from nexa.laboratorio.tramos import a_epoch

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
    ratio_cuentas = 1.0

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


DESDE = a_epoch("2025-07-01")
CALENTAMIENTO = DESDE - 30 * 86400


def completas():
    velas = [Fila(e) for e in range(DESDE, FIN, 3600)]
    metricas = [Fila(e) for e in range(CALENTAMIENTO, FIN, 12 * 3600)]
    cobros = [Fila(e) for e in range(DESDE, FIN, 8 * 3600)]
    return velas, metricas, cobros


def test_datos_completos():
    assert reserva.faltan_datos(*completas(), DESDE, FIN) == []
    assert reserva.faltan_datos([], [], [], DESDE, FIN) == ["velas", "métricas", "funding"]


@pytest.mark.parametrize(("serie", "nombre"), [(0, "velas"), (1, "métricas"), (2, "funding")])
def test_un_hueco_en_cualquier_punto_impide_abrir(serie, nombre):
    for donde in (slice(0, 2), slice(100, 102), slice(-2, None)):  # Al principio, en medio y al final.
        datos = list(completas())
        del datos[serie][donde]  # Dos seguidos: un hueco mayor que lo tolerado.
        assert reserva.faltan_datos(*datos, DESDE, FIN) == [nombre]


def test_metricas_sin_ratio_de_cuentas_no_cuentan():
    velas, metricas, cobros = completas()
    metricas[50].ratio_cuentas = None
    assert reserva.faltan_datos(velas, metricas, cobros, DESDE, FIN) == ["métricas"]


@pytest.fixture
def falso(monkeypatch):
    """Sustituye los datos y el cálculo; devuelve los periodos que se piden evaluar."""
    pedidos = []
    datos = list(completas())
    datos[1] = [Fila(a_epoch("2020-09-01")), *datos[1]]
    monkeypatch.setattr(reserva.btc_datos, "cargar_todo", lambda raiz, config: (*datos, None))
    monkeypatch.setattr(reserva, "faltan_datos", lambda *a: [])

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
    monkeypatch.setattr(reserva, "faltan_datos", lambda *a: ["velas"])
    with pytest.raises(SystemExit, match="velas"):
        reserva.ejecutar(tmp_path, CONFIG, abrir=True)
    assert falso == [] and not (tmp_path / "datos" / "resultados" / reserva.MARCA).exists()


def test_un_solo_fallo_no_confirma():
    texto = reserva.informe(BUENA._replace(caida=21.0), DESDE, FIN, abrir=True)
    assert "NO confirmada" in texto


def test_la_marca_no_se_sobrescribe(tmp_path, falso, monkeypatch):
    marca = tmp_path / "datos" / "resultados" / reserva.MARCA

    def evaluar(*args):  # Otra ejecución la guarda mientras esta calcula.
        marca.parent.mkdir(parents=True)
        marca.write_text("otra", encoding="utf-8")
        return BUENA

    monkeypatch.setattr(reserva, "evaluar", evaluar)
    with pytest.raises(FileExistsError):
        reserva.ejecutar(tmp_path, CONFIG, abrir=True)
    assert marca.read_text(encoding="utf-8") == "otra"


@pytest.mark.parametrize("opcion", ["--a", "--abrir", "--abrir-reserv"])
def test_las_abreviaturas_no_abren_la_reserva(monkeypatch, opcion):
    llamadas = []
    monkeypatch.setattr(reserva, "ejecutar", lambda *a: llamadas.append(a))
    monkeypatch.setattr("sys.argv", ["nexa", "btc-reserva", opcion])
    with pytest.raises(SystemExit):
        principal.main()
    assert llamadas == []


def test_evaluar_usa_la_regla_de_e812_y_la_base_de_e813(monkeypatch):
    pedido = {}
    monkeypatch.setattr(reserva.btc_datos, "observar", lambda *a: ["horas"])
    monkeypatch.setattr(reserva.btc_publico, "puntos", lambda *a: [])
    monkeypatch.setattr(reserva.btc_publico, "senales", lambda horas: [])

    def resultados(*args):
        pedido["salida"] = args[-3:]
        return {}

    op = Operacion(DESDE, DESDE + 1, 1, -1.0, -1.0, False, reserva.btc_publico.VARIANTE)

    def comparar(operaciones, tabla, subidas, ventanas):
        pedido["base"], pedido["ventanas"] = subidas, ventanas
        return BUENA.control

    monkeypatch.setattr(reserva.btc_reglas, "resultados", resultados)
    monkeypatch.setattr(reserva.btc_reglas, "operar", lambda *a: [op])
    monkeypatch.setattr(reserva.btc_tendencia, "con_subida", lambda horas: {"subidas"})
    monkeypatch.setattr(reserva.btc_tendencia, "comparar", comparar)
    e = reserva.evaluar([], [], [], None, CONFIG | {"estrategia": {"velas_rango": 2}}, DESDE, FIN)
    assert pedido["salida"] == ((2,), 1, 24)  # Stop de 2 rangos, objetivo 1R, 24 velas.
    assert pedido["base"] == {"subidas"}
    assert len(pedido["ventanas"]) == 6 and pedido["ventanas"][0].probar_hasta == a_epoch("2025-10-01")
    assert (e.caida, e.total) == (1.0, -1.0)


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

"""Pruebas de los límites de cada orden y del botón de parada."""

import pytest

from nexa.operar import parada
from nexa.operar.limites import Posicion, motivo_rechazo, reduce, riesgos
from nexa.operar.ordenes import ErrorCuenta

REGLAS = {"perdida_maxima_pct": 1, "perdida_diaria_pct": 2, "riesgo_abierto_pct": 3,
          "riesgo_correlacionado_pct": 1.5, "correlacionados": [["BTCUSD", "ETHUSD"]]}
SALDO = 10_000  # 1 % = 100, 3 % = 300, 1,5 % = 150.


def pos(simbolo, riesgo, pareja="", cuenta="futuros"):
    """Posición que arriesga `riesgo` USD: distancia del 10 % sobre un precio de 100."""
    return Posicion(cuenta, simbolo, riesgo / 10, 100.0, 0.10, pareja)


def motivo(tocada, libro=(), antes=0.0, saldo=SALDO, del_dia=SALDO):
    return motivo_rechazo(REGLAS, list(libro), tocada, antes, saldo, del_dia, 0.0)


@pytest.mark.parametrize("tocada, libro, esperado", [
    (pos("MES", 100), [], None),  # Justo el 1 %.
    (pos("MES", 101), [], "riesgo_por_posicion"),
    (pos("MES", 100), [pos("A", 100), pos("B", 100)], None),
    (pos("MES", 100), [pos("A", 100), pos("B", 101)], "riesgo_abierto"),
    (pos("ETHUSDT", 60), [pos("BTCUSDT", 100)], "riesgo_correlacionado"),
    (pos("MES", 60), [pos("BTCUSDT", 100), pos("ETHUSDT", 50)], None),  # No es de ese grupo.
])
def test_limites_en_porcentaje_del_saldo(tocada, libro, esperado):
    assert motivo(tocada, libro) == esperado


def test_la_pareja_cubierta_cuenta_una_vez():
    btc = [pos("BTCUSDT", 100, "f-BTC", "contado")]
    assert motivo(pos("BTCUSDT", 100, "f-BTC"), btc) is None
    assert riesgos([*btc, pos("BTCUSDT", 80, "f-BTC")], 0.0) == {"f-BTC": (100.0, "BTCUSDT")}


def test_con_la_perdida_del_dia_no_se_abre_pero_si_se_reduce():
    assert motivo(pos("MES", 10), saldo=9800) == "perdida_diaria"
    assert motivo(pos("MES", 10), saldo=9801) is None
    assert motivo(pos("MES", 10), antes=5, saldo=9000) is None  # De 5 a 1 unidades: reduce.
    assert motivo(pos("MES", 500), antes=100) is None  # Reducir nunca se bloquea.


def test_cambiar_de_lado_no_es_reducir():
    assert reduce(2, 1) and reduce(-2, 0) and not reduce(2, -1) and not reduce(1, 2)


class Cuenta:
    def __init__(self, posiciones, falla=(), tope=None):
        self.libro, self.falla, self.tope, self.hecho = dict(posiciones), set(falla), tope, []

    def cancelar_todo(self):
        self.hecho.append("cancelar")
        if "cancelar" in self.falla:
            raise ErrorCuenta("caída")

    def posiciones(self):
        return dict(self.libro)

    def redondear(self, simbolo, cantidad):
        return 0 if cantidad < 0.001 else min(cantidad, self.tope or cantidad)

    def enviar(self, simbolo, lado, cantidad, id_cliente, reducir=False):
        if simbolo in self.falla:
            raise ErrorCuenta("rechazada")
        self.hecho.append((simbolo, lado, cantidad, reducir))
        self.libro[simbolo] -= cantidad if lado == "SELL" else -cantidad


def test_parar_cancela_y_cierra_aunque_algo_falle():
    roto = Cuenta({"BTCUSDT": -1.0, "ETHUSDT": 2.0}, falla={"cancelar", "BTCUSDT"})
    bien = Cuenta({"MES": 3.0, "polvo": 0.0001}, tope=2)
    fallos = parada.cerrar_todo({"futuros": roto, "ibkr": bien})
    assert len(fallos) == 2 and roto.libro == {"BTCUSDT": -1.0, "ETHUSDT": 0.0}
    assert bien.hecho == ["cancelar", ("MES", "SELL", 2, True), ("MES", "SELL", 1.0, True)]


def test_la_marca_queda_hasta_reanudar(tmp_path):
    assert not parada.activa(tmp_path)
    parada.activar(tmp_path)
    assert parada.activa(tmp_path)
    parada.reanudar(tmp_path)
    assert not parada.activa(tmp_path)

"""Pruebas de los límites de cada orden y del botón de parada."""

import pytest

from nexa.operar import cuentas as cuentas_practica
from nexa.operar import parada
from nexa.operar.binance import Futuros
from nexa.operar.limites import Posicion, motivo_rechazo, reduce, riesgos
from nexa.operar.ordenes import Ejecucion, ErrorCuenta
from nexa.operar.seguridad import Bloqueo
from tests.operar.test_conexion import FUT, SPOT, Web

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

    def precio(self, simbolo):
        return 100.0

    def abiertas(self):
        return []

    def redondear(self, simbolo, cantidad, precio=None):
        return 0 if cantidad < 0.001 else min(cantidad, self.tope or cantidad)

    def enviar(self, simbolo, lado, cantidad, id_cliente, reducir=False):
        if simbolo in self.falla:
            raise ErrorCuenta("rechazada")
        self.hecho.append((simbolo, lado, cantidad, reducir))
        self.libro[simbolo] -= cantidad if lado == "SELL" else -cantidad
        return Ejecucion("1", cantidad, 100.0, {})


def test_parar_cancela_y_cierra_aunque_algo_falle():
    roto = Cuenta({"BTCUSDT": -1.0, "ETHUSDT": 2.0}, falla={"cancelar", "BTCUSDT"})
    bien = Cuenta({"MES": 3.0, "polvo": 0.0001}, tope=2)
    fallos = parada.cerrar_todo({"futuros": roto, "ibkr": bien}, dormir=lambda s: None)
    assert len(fallos) == 2 and roto.libro == {"BTCUSDT": -1.0, "ETHUSDT": 0.0}
    assert bien.hecho == ["cancelar", ("MES", "SELL", 2, True), ("MES", "SELL", 1.0, True)]


class EnCola(Cuenta):
    """Mercado cerrado: la orden no se ejecuta y la posición no cambia."""

    def enviar(self, simbolo, lado, cantidad, id_cliente, reducir=False):
        self.hecho.append((simbolo, lado, cantidad, reducir))
        return Ejecucion("1", 0.0, 0.0, {})


def test_parar_no_repite_una_orden_sin_ejecutar():
    cuenta = EnCola({"MES": 10.0})
    fallos = parada.cerrar_todo({"ibkr": cuenta}, dormir=lambda s: None)
    assert cuenta.hecho == ["cancelar", ("MES", "SELL", 10.0, True)]
    assert len(fallos) == 1 and "en cola" in fallos[0]


def test_parar_recoge_lo_que_entra_despues_y_sigue_ante_un_error_inesperado():
    class Rara(Cuenta):
        def cancelar_todo(self):
            raise TypeError("forma inesperada")

    rara, otra = Rara({"BTCUSDT": -1.0}), Cuenta({})

    def llega_tarde(_):
        otra.libro["ETHUSDT"] = 2.0

    fallos = parada.cerrar_todo({"futuros": rara, "contado": otra}, dormir=llega_tarde)
    assert rara.libro == {"BTCUSDT": 0.0} and otra.libro == {"ETHUSDT": 0.0}
    assert fallos == ["futuros: no se pudieron cancelar las órdenes (TypeError)"]


def test_un_bloqueo_de_ibkr_no_impide_cerrar_binance(tmp_path, monkeypatch):
    def papel(*_):
        raise Bloqueo("sesión real")

    monkeypatch.setattr(cuentas_practica, "Papel", papel)
    (tmp_path / ".env").write_text("BINANCE_TESTNET_API_KEY=a\nBINANCE_TESTNET_API_SECRET=b\n", encoding="utf-8")
    config = {"automatico": {"binance_contado": SPOT, "binance_futuros": FUT, "mercados_binance": ["BTCUSDT"],
                             "ibkr": {"activo": True, "equipo": "127.0.0.1", "puerto": 4001, "cliente": 1}}}
    fallos = []
    assert list(cuentas_practica.abrir(tmp_path, config, fallos=fallos)) == ["contado"] and "ibkr" in fallos[0]
    with pytest.raises(Bloqueo):
        cuentas_practica.abrir(tmp_path, config)


@pytest.mark.parametrize("error", [RuntimeError("bucle de eventos"), ImportError("ib_async")])
def test_cualquier_error_al_conectar_con_ibkr_deja_cerrar_binance(tmp_path, monkeypatch, error):
    def papel(*_):
        raise error

    monkeypatch.setattr(cuentas_practica, "Papel", papel)
    (tmp_path / ".env").write_text("BINANCE_TESTNET_API_KEY=a\nBINANCE_TESTNET_API_SECRET=b\n", encoding="utf-8")
    config = {"automatico": {"binance_contado": SPOT, "binance_futuros": FUT, "mercados_binance": ["BTCUSDT"],
                             "ibkr": {"activo": True, "equipo": "127.0.0.1", "puerto": 4002, "cliente": 1}}}
    fallos = []
    assert list(cuentas_practica.abrir(tmp_path, config, fallos=fallos)) == ["contado"]
    assert fallos == [f"ibkr: {type(error).__name__}"]
    with pytest.raises(type(error)):
        cuentas_practica.abrir(tmp_path, config)


def test_una_forma_inesperada_de_las_condicionales_es_un_error_de_cuenta():
    web = Web({("GET", "/fapi/v1/openOrders"): [{"orderId": 1, "symbol": "BTCUSDT", "side": "BUY", "origQty": "1"}],
               ("GET", "/fapi/v1/openAlgoOrders"): {"total": 0, "orders": []}, ("DELETE", "/fapi/v1/order"): {}})
    with pytest.raises(ErrorCuenta):
        Futuros(FUT, "k", "s", ["BTCUSDT"], enviar=web).cancelar_todo()
    assert any(p.get_method() == "DELETE" for p in web.pedidas)


def test_la_marca_queda_hasta_reanudar(tmp_path):
    assert not parada.activa(tmp_path)
    parada.activar(tmp_path)
    assert parada.activa(tmp_path)
    parada.reanudar(tmp_path)
    assert not parada.activa(tmp_path)


class Vigilada(Cuenta):
    """Apunta cuándo se le pide el precio y rechaza lo que no llega a 5 USDT."""

    def precio(self, simbolo):
        self.hecho.append("precio")
        return 100.0

    def redondear(self, simbolo, cantidad, precio=None):
        return 0 if precio is not None and cantidad * precio < 5 else super().redondear(simbolo, cantidad)

    def enviar(self, simbolo, lado, cantidad, id_cliente, reducir=False):
        if cantidad * 100 < 5:
            raise ErrorCuenta("Filter failure: NOTIONAL")
        return super().enviar(simbolo, lado, cantidad, id_cliente, reducir)


def test_parar_no_pide_precios_antes_de_cerrar():
    cuenta = Vigilada({"BTCUSDT": 2.0})
    hechas = []
    assert parada.cerrar_todo({"contado": cuenta}, dormir=lambda s: None, hechas=hechas) == []
    assert cuenta.hecho[:2] == ["cancelar", ("BTCUSDT", "SELL", 2.0, True)]
    assert hechas[0]["precio_referencia"] == 100.0 and "precio" in cuenta.hecho[2:]


def test_un_resto_rechazado_por_pequeno_no_es_un_fallo():
    cuenta = Vigilada({"BTCUSDT": 0.01})  # 1 USDT.
    assert parada.cerrar_todo({"contado": cuenta}, dormir=lambda s: None) == []
    assert cuenta.libro == {"BTCUSDT": 0.01}

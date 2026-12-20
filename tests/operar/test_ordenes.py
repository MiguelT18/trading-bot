"""Pruebas del envío y la cancelación de órdenes, con cuentas simuladas."""

from types import SimpleNamespace as N
from urllib.parse import parse_qsl

from nexa.operar.binance import Contado, Futuros
from nexa.operar.ibkr import Papel
from nexa.operar.ordenes import Abierta, ErrorCuenta
from tests.operar.test_conexion import FUT, IB, SPOT, Web


def campos(peticion):
    return dict(parse_qsl(peticion.full_url.split("?")[1]))


def filtros(paso="0.001"):
    return [{"filterType": "LOT_SIZE", "stepSize": paso, "minQty": paso},
            {"filterType": "MIN_NOTIONAL", "notional": "100"}, {"filterType": "PRICE_FILTER", "tickSize": "0.10"}]


def test_contado_envia_a_mercado_y_suma_las_comisiones():
    web = Web({("POST", "/api/v3/order"): {"orderId": 7, "executedQty": "0.002", "cummulativeQuoteQty": "100",
                                           "fills": [{"commission": "0.1", "commissionAsset": "USDT"}] * 2}})
    hecho = Contado(SPOT, "k", "s", ["BTCUSDT"], enviar=web).enviar("BTCUSDT", "BUY", 0.00002, "nx-1")
    assert (hecho.id, hecho.precio, hecho.comisiones) == ("7", 50_000, {"USDT": 0.2})
    assert campos(web.pedidas[0])["quantity"] == "0.00002"  # Sin notación científica.


def test_redondea_hacia_abajo_y_respeta_el_minimo():
    web = Web({("GET", "/fapi/v1/exchangeInfo"): {"symbols": [{"symbol": "BTCUSDT", "filters": filtros()}]}})
    cuenta = Futuros(FUT, "k", "s", ["BTCUSDT"], enviar=web)
    assert cuenta.redondear("BTCUSDT", 0.0129) == 0.012
    assert cuenta.redondear("BTCUSDT", 0.0005) == 0
    assert cuenta.redondear("BTCUSDT", 0.001, precio=50_000) == 0  # 50 USDT: no llega a los 100 mínimos.


def test_futuros_reduce_sin_abrir_y_pone_el_stop_como_condicional():
    web = Web({("POST", "/fapi/v1/order"): {"orderId": 8, "executedQty": "1", "avgPrice": "10", "status": "FILLED"},
               ("GET", "/fapi/v1/userTrades"): [{"commission": "0.5", "commissionAsset": "USDT"}],
               ("GET", "/fapi/v1/exchangeInfo"): {"symbols": [{"symbol": "BTCUSDT", "filters": filtros()}]},
               ("POST", "/fapi/v1/algoOrder"): {"algoId": 9}})
    cuenta = Futuros(FUT, "k", "s", ["BTCUSDT"], enviar=web)
    assert cuenta.enviar("BTCUSDT", "BUY", 1, "nx-2", reducir=True).comisiones == {"USDT": 0.5}
    assert campos(web.pedidas[0])["reduceOnly"] == "true"
    assert cuenta.stop("BTCUSDT", "SELL", 1, 9.0345, "nx-3") == "9"
    stop = campos(web.pedidas[-1])
    assert (stop["type"], stop["triggerPrice"], stop["reduceOnly"]) == ("STOP_MARKET", "9", "true")


def test_si_no_se_leen_las_comisiones_la_orden_sigue_hecha():
    def caida(_):
        raise OSError

    web = Web({("POST", "/fapi/v1/order"): {"orderId": 8, "executedQty": "1", "avgPrice": "10", "status": "FILLED"},
               ("GET", "/fapi/v1/userTrades"): caida})
    assert Futuros(FUT, "k", "s", ["BTCUSDT"], enviar=web).enviar("BTCUSDT", "SELL", 1, "nx").cantidad == 1


def test_cancelar_todo_en_futuros_incluye_los_stops():
    web = Web({("GET", "/fapi/v1/openOrders"): [{"orderId": 1, "symbol": "BTCUSDT", "side": "BUY", "origQty": "1"}],
               ("GET", "/fapi/v1/openAlgoOrders"): [{"algoId": 2, "symbol": "BTCUSDT", "side": "SELL"}],
               ("DELETE", "/fapi/v1/order"): {}, ("DELETE", "/fapi/v1/algoOrder"): {}})
    Futuros(FUT, "k", "s", ["BTCUSDT"], enviar=web).cancelar_todo()
    borradas = [campos(p) for p in web.pedidas if p.get_method() == "DELETE"]
    assert borradas[0]["orderId"] == "1" and borradas[1]["algoId"] == "2"


def test_contado_solo_cancela_donde_hay_ordenes():
    web = Web({("GET", "/api/v3/openOrders"): lambda p: [] if "ETH" in p.full_url else
               [{"orderId": 1, "symbol": "BTCUSDT", "side": "BUY", "origQty": "1", "type": "LIMIT"}],
               ("DELETE", "/api/v3/openOrders"): []})
    Contado(SPOT, "k", "s", ["BTCUSDT", "ETHUSDT"], enviar=web).cancelar_todo()
    assert [campos(p)["symbol"] for p in web.pedidas if p.get_method() == "DELETE"] == ["BTCUSDT"]


def test_si_la_respuesta_no_trae_el_resultado_se_consulta_la_orden():
    consultas = iter([{"orderId": 8, "executedQty": "0", "avgPrice": "0", "status": "NEW"},
                      {"orderId": 8, "executedQty": "1", "avgPrice": "10", "status": "FILLED"}])
    web = Web({("POST", "/fapi/v1/order"): {"orderId": 8, "status": "NEW"},
               ("GET", "/fapi/v1/order"): lambda p: next(consultas), ("GET", "/fapi/v1/userTrades"): []})
    cuenta = Futuros(FUT, "k", "s", ["BTCUSDT"], enviar=web)
    cuenta._dormir = lambda s: None
    hecho = cuenta.enviar("BTCUSDT", "SELL", 1, "nx-4")
    assert (hecho.cantidad, hecho.precio) == (1, 10)
    assert campos(web.pedidas[1])["origClientOrderId"] == "nx-4"


def test_una_respuesta_ilegible_es_un_error_de_cuenta_y_no_una_caida():
    web = Web({("POST", "/fapi/v1/order"): {}, ("GET", "/fapi/v1/order"): {}})
    cuenta = Futuros(FUT, "k", "s", ["BTCUSDT"], enviar=web)
    cuenta._dormir = lambda s: None
    try:
        cuenta.enviar("BTCUSDT", "SELL", 1, "nx-5")
    except ErrorCuenta as error:
        assert "nx-5" in str(error)
    else:
        raise AssertionError("sin resultado no hay ejecución")


class Gateway(IB):
    def __init__(self):
        super().__init__()
        self.puestas, self.canceladas = [], []
        self.contrato = N(localSymbol="MES", symbol="MES", exchange="")

    def positions(self):
        return [N(contract=self.contrato, position=2.0)]

    def placeOrder(self, contrato, orden):
        orden.orderId = len(self.puestas) + 1
        self.puestas.append((contrato, orden))
        parte = N(commissionReport=N(currency="USD", commission=1.0))
        return N(order=orden, fills=[parte], isDone=lambda: True, orderStatus=N(filled=2, avgFillPrice=5.0))

    def reqAllOpenOrders(self):
        pass

    def openTrades(self):
        return [N(order=o, contract=c) for c, o in self.puestas]

    def cancelOrder(self, orden):
        self.canceladas.append(orden.orderId)


def test_ibkr_envia_pone_stops_y_cancela():
    ib = Gateway()
    cuenta = Papel("127.0.0.1", 4002, 1, ib=ib)
    assert cuenta.enviar("MES", "SELL", 2, "nx-1").comisiones == {"USD": 1.0}
    cuenta.stop("MES", "SELL", 2, 4.0, "nx-2")
    assert [o.es_stop for o in cuenta.abiertas()] == [False, True]
    cuenta.cancelar(Abierta("2", "MES", "SELL", 2, True))
    assert ib.canceladas == [2] and ib.contrato.exchange == "SMART"
    try:
        cuenta.enviar("GC", "BUY", 1, "nx")
    except ErrorCuenta as error:
        assert "contrato" in str(error)
    else:
        raise AssertionError("sin contrato no se envía")

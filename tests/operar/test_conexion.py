"""Pruebas de la conexión y del bloqueo de cuentas reales, sin red."""

import hashlib
import hmac
import json
from pathlib import Path
from types import SimpleNamespace as N

import pytest
import yaml

from nexa.operar import cuentas
from nexa.operar.binance import Contado, Futuros
from nexa.operar.ibkr import Papel
from nexa.operar.ordenes import ErrorCuenta
from nexa.operar.seguridad import Bloqueo

CONFIG = yaml.safe_load((Path(__file__).parents[2] / "config.yaml").read_text(encoding="utf-8"))
SPOT, FUT = "https://testnet.binance.vision", "https://demo-fapi.binance.com"


class Web:
    """Responde según la ruta y guarda las peticiones."""

    def __init__(self, respuestas):
        self.respuestas, self.pedidas = respuestas, []

    def __call__(self, peticion):
        self.pedidas.append(peticion)
        ruta = peticion.full_url.split("?")[0].split(".com")[-1].split(".vision")[-1]
        respuesta = self.respuestas[(peticion.get_method(), ruta)]
        return json.dumps(respuesta(peticion) if callable(respuesta) else respuesta).encode()


@pytest.mark.parametrize("clase, url", [
    (Contado, "https://api.binance.com"), (Contado, "https://api.binance.com/api"), (Contado, FUT),
    (Contado, "http://testnet.binance.vision"), (Contado, "https://demo-api.binance.com.otro.es"),
    (Contado, "https://demo-api.binance.com/api/api"), (Futuros, "https://testnet.binancefuture.com"),
    (Futuros, "https://fapi.binance.com"), (Futuros, "https://demo-fapi.binance.com.otro.es"),
])
def test_una_direccion_real_no_arranca(clase, url):
    with pytest.raises(Bloqueo):
        clase(url, "clave", "secreto", ["BTCUSDT"])


def test_la_peticion_va_firmada_y_el_saldo_solo_cuenta_lo_vigilado():
    web = Web({("GET", "/api/v3/account"): {"balances": [
        {"asset": "USDT", "free": "90", "locked": "10"}, {"asset": "BTC", "free": "2", "locked": "0"},
        {"asset": "DOGE", "free": "1000", "locked": "0"}]},
        ("GET", "/api/v3/ticker/price"): {"price": "50"}})
    cuenta = Contado(SPOT, "mi-clave", "mi-secreto", ["BTCUSDT"], enviar=web, reloj=lambda: 1.5)
    assert cuenta.saldo() == 200 and cuenta.posiciones() == {"BTCUSDT": 2.0}
    pedida = web.pedidas[0]
    consulta, firma = pedida.full_url.split("?")[1].split("&signature=")
    assert firma == hmac.new(b"mi-secreto", consulta.encode(), hashlib.sha256).hexdigest()
    assert "timestamp=1500" in consulta and pedida.get_header("X-mbx-apikey") == "mi-clave"
    assert "mi-secreto" not in pedida.full_url


def test_futuros_lee_saldo_y_posiciones_y_rechaza_el_modo_de_cobertura():
    posicion = {"symbol": "BTCUSDT", "positionAmt": "-0.5", "positionSide": "BOTH"}
    web = Web({("GET", "/fapi/v3/account"): {"totalMarginBalance": "1234.5"},
               ("GET", "/fapi/v3/positionRisk"): [posicion, posicion | {"symbol": "ETHUSDT", "positionAmt": "0"}]})
    cuenta = Futuros(FUT, "k", "s", ["BTCUSDT"], enviar=web)
    assert cuenta.saldo() == 1234.5 and cuenta.posiciones() == {"BTCUSDT": -0.5}
    posicion["positionSide"] = "SHORT"
    with pytest.raises(ErrorCuenta, match="una dirección"):
        cuenta.posiciones()


def test_un_fallo_de_red_no_ensena_la_firma():
    def caida(peticion):
        raise OSError(peticion.full_url)

    with pytest.raises(ErrorCuenta) as error:
        Contado(SPOT, "k", "s", ["BTCUSDT"], enviar=caida).posiciones()
    assert "signature" not in str(error.value) and error.value.__suppress_context__


class IB:
    def __init__(self, cuentas=("DU123",)):
        self.cuentas, self.abierta = list(cuentas), False

    def connect(self, *args, **kwargs):
        self.abierta = True

    def disconnect(self):
        self.abierta = False

    def managedAccounts(self):
        return self.cuentas

    def accountSummary(self):
        return [N(tag="Otro", value="1"), N(tag="NetLiquidation", value="1000000")]

    def positions(self):
        return [N(contract=N(localSymbol="MES", symbol="MES"), position=2.0)]


def test_ibkr_en_papel_lee_saldo_y_posiciones():
    cuenta = Papel("127.0.0.1", 4002, 1, ib=IB())
    assert cuenta.saldo() == 1_000_000 and cuenta.posiciones() == {"MES": 2.0}


@pytest.mark.parametrize("equipo, puerto", [("127.0.0.1", 4001), ("127.0.0.1", 7496), ("10.0.0.2", 4002)])
def test_el_puerto_real_no_se_toca(equipo, puerto):
    ib = IB()
    with pytest.raises(Bloqueo):
        Papel(equipo, puerto, 1, ib=ib)
    assert not ib.abierta


@pytest.mark.parametrize("lista", [["U123"], ["DU1", "U2"], []])
def test_una_cuenta_real_se_desconecta_y_no_arranca(lista):
    ib = IB(lista)
    with pytest.raises(Bloqueo):
        Papel("127.0.0.1", 4002, 1, ib=ib)
    assert not ib.abierta


TODAS = [c for par in cuentas.CLAVES.values() for c in par] + list(cuentas.IBKR)


def configurar(**cambios):
    return CONFIG | {"automatico": CONFIG["automatico"] | cambios}


def test_abrir_usa_las_claves_de_cada_direccion_y_bloquea_una_url_real(tmp_path, monkeypatch):
    for clave in TODAS:
        monkeypatch.delenv(clave, raising=False)
    with pytest.raises(Bloqueo, match="BINANCE_DEMO_API_KEY"):
        cuentas.abrir(tmp_path, CONFIG, con_ibkr=False)
    (tmp_path / ".env").write_text("BINANCE_DEMO_API_KEY=a\nBINANCE_DEMO_API_SECRET='b'\n", encoding="utf-8")
    assert list(cuentas.abrir(tmp_path, CONFIG, con_ibkr=False)) == ["contado", "futuros"]
    # La testnet de contado tiene sus propias claves: las de Demo no se le envían.
    testnet = configurar(binance_contado=SPOT + "/api")
    assert list(cuentas.abrir(tmp_path, testnet, con_ibkr=False)) == ["futuros"]
    (tmp_path / ".env").write_text("BINANCE_TESTNET_API_KEY=c\nBINANCE_TESTNET_API_SECRET=d\n", encoding="utf-8")
    assert cuentas.abrir(tmp_path, testnet, con_ibkr=False)["contado"].url == SPOT
    with pytest.raises(Bloqueo):
        cuentas.abrir(tmp_path, configurar(binance_futuros="https://fapi.binance.com"), con_ibkr=False)


def test_el_puerto_de_ibkr_del_env_manda_y_tambien_se_bloquea(tmp_path, monkeypatch):
    for clave in TODAS:
        monkeypatch.delenv(clave, raising=False)
    (tmp_path / ".env").write_text("IBKR_PORT=4001\n", encoding="utf-8")
    with pytest.raises(Bloqueo, match="4001"):
        cuentas.abrir(tmp_path, CONFIG, con_ibkr=False)

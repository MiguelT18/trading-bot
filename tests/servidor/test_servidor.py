"""Pruebas del gráfico de Zentora: velas en vivo y servidor local."""

import json
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest
import yaml

from nexa.mercado.deriv import ErrorDeriv
from nexa.servidor import api as servidor
from nexa.servidor.velas_vivo import CADUCIDAD, CADUCIDAD_PRECIO, ESPACIADO, Velas

VELA = {"epoch": "60", "open": "1", "high": "3", "low": "0.5", "close": "2"}


SIMBOLOS = {"EURUSD": "frxEURUSD", "XAUUSD": "frxXAUUSD", "USDJPY": "frxUSDJPY", "Japan 225": "OTC_N225"}


class Reloj:
    def __init__(self):
        self.ahora, self.esperas = 100.0, []

    def __call__(self):
        return self.ahora

    def dormir(self, segundos):
        self.esperas.append(segundos)
        self.ahora += segundos


def crear_velas(respuesta=None):
    reloj, pedidos = Reloj(), []

    def pedir(mensaje):
        pedidos.append(mensaje)
        return respuesta or {"candles": [VELA]}

    return Velas(SIMBOLOS, pedir, reloj, reloj.dormir), reloj, pedidos


def test_convierte_las_velas_y_pide_la_temporalidad_correcta():
    velas, _, pedidos = crear_velas()
    assert velas.ultimas("EURUSD", "15m") == [
        {"time": 60, "open": 1.0, "high": 3.0, "low": 0.5, "close": 2.0}
    ]
    assert pedidos[0]["ticks_history"] == "frxEURUSD"
    assert pedidos[0]["granularity"] == 900 and pedidos[0]["end"] == "latest"


def test_la_cache_caduca_y_se_respeta_el_ritmo():
    velas, reloj, pedidos = crear_velas()
    velas.ultimas("EURUSD", "1m")
    velas.ultimas("EURUSD", "1m")
    assert len(pedidos) == 1
    velas.ultimas("XAUUSD", "1m")  # Otra petición seguida: espera su turno.
    assert reloj.esperas[-1] == pytest.approx(ESPACIADO)
    reloj.ahora += CADUCIDAD
    velas.ultimas("EURUSD", "1m")
    assert len(pedidos) == 3


def test_rechaza_lo_desconocido_y_los_errores_de_deriv():
    velas, _, pedidos = crear_velas()
    for mal in (("OTRO", "1m"), ("EURUSD", "2m")):
        with pytest.raises(ValueError):
            velas.ultimas(*mal)
    assert not pedidos
    con_error, _, _ = crear_velas({"error": {"message": "no"}})
    with pytest.raises(ErrorDeriv):
        con_error.ultimas("EURUSD", "1m")


def test_los_precios_se_llenan_de_uno_en_uno_y_respetan_el_ritmo():
    velas, reloj, pedidos = crear_velas({"candles": [VELA, {**VELA, "close": "2.5"}]})
    primera = velas.precios()
    assert len(pedidos) == 1 and pedidos[0]["count"] == 2 and pedidos[0]["granularity"] == 86400
    assert primera[0] == {"mercado": "EURUSD", "precio": 2.5, "anterior": 2.0, "pendiente": False}
    assert [p["pendiente"] for p in primera[1:]] == [True, True, True]
    for _ in SIMBOLOS:
        ultima = velas.precios()
    assert len(pedidos) == len(SIMBOLOS)  # Con todos frescos no se pide nada más.
    assert not any(p["pendiente"] for p in ultima)
    assert reloj.esperas[-1] == pytest.approx(ESPACIADO)
    reloj.ahora += CADUCIDAD_PRECIO
    velas.precios()
    assert pedidos[-1]["ticks_history"] == "frxEURUSD"  # Primero el más antiguo.


def test_un_mercado_que_falla_no_bloquea_a_los_demas():
    velas, _, pedidos = crear_velas({"error": {"message": "no"}})
    velas.precios()
    segunda = velas.precios()
    assert [p["ticks_history"] for p in pedidos] == ["frxEURUSD", "frxXAUUSD"]
    assert segunda[0] == {"mercado": "EURUSD", "precio": None, "anterior": None, "pendiente": False}


@pytest.fixture
def direccion():
    velas, _, _ = crear_velas()
    web = servidor.crear(velas, 0, {"mercados": {"EURUSD": {"decimales": 5, "lote_minimo": 0.01}}})
    threading.Thread(target=web.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{web.server_address[1]}"
    web.shutdown()
    web.server_close()


def leer(url, anfitrion=None):
    peticion = urllib.request.Request(url, headers={"Host": anfitrion} if anfitrion else {})
    try:
        with urllib.request.urlopen(peticion, timeout=5) as respuesta:
            return respuesta.status, respuesta.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def test_entrega_las_opciones_y_las_velas(direccion):
    assert json.loads(leer(direccion + "/api/opciones")[1])["mercados"] == [
        {"nombre": "EURUSD", "decimales": 5, "lote_minimo": 0.01}
    ]
    estado, cuerpo = leer(direccion + "/api/velas?mercado=EURUSD&temporalidad=1m")
    assert estado == 200 and json.loads(cuerpo)["velas"][0]["time"] == 60


def test_solo_es_una_api_y_no_atiende_a_otro_anfitrion(direccion):
    for ruta in ("/", "/../servidor.py"):
        assert leer(direccion + ruta)[0] == 404
    assert leer(direccion + "/api/velas?mercado=X&temporalidad=1m")[0] == 400
    assert leer(direccion + "/api/opciones", "malo.example")[0] == 403


def test_si_deriv_falla_responde_502():
    velas, _, _ = crear_velas({"error": {"message": "caído"}})
    web = servidor.crear(velas, 0)
    threading.Thread(target=web.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{web.server_address[1]}/api/velas?mercado=EURUSD&temporalidad=1m"
        assert leer(url)[0] == 502
    finally:
        web.shutdown()
        web.server_close()


def test_solo_escucha_en_este_equipo():
    velas, _, _ = crear_velas()
    web = servidor.crear(velas, 0)
    try:
        assert web.server_address[0] == "127.0.0.1"
    finally:
        web.server_close()


def test_el_ritmo_no_pasa_de_30_peticiones_por_minuto():
    assert ESPACIADO >= 2.0


def test_la_ficha_de_riesgo_por_la_api():
    velas, _, _ = crear_velas()
    config = yaml.safe_load((Path(__file__).parents[2] / "config.yaml").read_text(encoding="utf-8"))
    web = servidor.crear(velas, 0, config)
    threading.Thread(target=web.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{web.server_address[1]}/api/ficha?mercado="
        estado, cuerpo = leer(url + "XAUUSD&entrada=2000&stop=1999&objetivo=2003&lote=0.01")
        datos = json.loads(cuerpo)
        assert estado == 200 and datos["direccion"] == "compra" and datos["perdida"] > 1
        estado, cuerpo = leer(url + "XAUUSD&entrada=2000&stop=1999&lote=0.02&saldo=100")
        datos = json.loads(cuerpo)
        assert (datos["lote"], datos["limite"], datos["riesgo_usd"]) == (0.02, 1.0, 0.5)
        datos = json.loads(leer(url + "XAUUSD&entrada=2000&stop=1999&saldo=400&riesgo=0.5")[1])
        assert (datos["riesgo_usd"], datos["limite"]) == (2.0, 4.0) and datos["lote_por_riesgo"] == 0.01
        assert leer(url + "XAUUSD&entrada=2000&stop=1999&saldo=400&riesgo=2")[0] == 400
        # En yenes: el cambio sale del último cierre de USDJPY (2, en la vela de prueba).
        yenes = json.loads(leer(url + "Japan%20225&entrada=100&stop=99")[1])
        assert yenes["perdida"] == round((1 + 7.61) * 10 / 2, 2)
        for mala in ("XAUUSD&entrada=1e308&stop=1&lote=30", "XAUUSD&entrada=2000", "XAUUSD&entrada=x&stop=1",
                     "OTRO&entrada=1&stop=2", "USDJPY&entrada=0&stop=2"):
            estado, cuerpo = leer(url + mala)
            assert estado == 400 and json.loads(cuerpo)["error"]
    finally:
        web.shutdown()
        web.server_close()


def test_los_dibujos_por_la_api():
    velas, _, pedidos = crear_velas()
    config = yaml.safe_load((Path(__file__).parents[2] / "config.yaml").read_text(encoding="utf-8"))
    web = servidor.crear(velas, 0, config)
    threading.Thread(target=web.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{web.server_address[1]}/api/dibujos?mercado=EURUSD&temporalidad="
        estado, cuerpo = leer(url + "5m")
        datos = json.loads(cuerpo)
        assert estado == 200 and datos["dibujos"] == []
        assert [t["temporalidad"] for t in datos["tendencia"]] == ["1H", "15m"]
        assert [p["granularity"] for p in pedidos] == [300, 3600, 900]
        assert leer(url + "2m")[0] == 400
    finally:
        web.shutdown()
        web.server_close()


def test_la_api_no_usa_la_vela_en_formacion():
    # Cuatro velas planas y una quinta disparada, todavía en formación.
    planas = [{"epoch": i * 60, "open": 100, "high": 101, "low": 99, "close": 100} for i in range(4)]
    disparada = {"epoch": 240, "open": 100, "high": 200, "low": 99, "close": 200}
    velas, _, _ = crear_velas({"candles": [*planas, disparada]})
    estrategia = yaml.safe_load((Path(__file__).parents[2] / "config.yaml").read_text(encoding="utf-8"))["estrategia"]
    estrategia["tendencia"] = {"1H": {"n": 4, "umbral": 0.5}, "15m": {"n": 5, "umbral": 0.5}}
    web = servidor.crear(velas, 0, {"estrategia": estrategia})
    threading.Thread(target=web.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{web.server_address[1]}/api/dibujos?mercado=EURUSD&temporalidad=1m"
        hora, quince = json.loads(leer(url)[1])["tendencia"]
        assert (hora["direccion"], hora["fuerza"]) == ("lateral", 0.0)  # Solo las cuatro planas.
        assert quince["direccion"] is None  # Faltaría una vela para las cinco.
    finally:
        web.shutdown()
        web.server_close()

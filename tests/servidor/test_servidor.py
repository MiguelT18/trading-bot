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
from nexa.servidor.velas_vivo import CADUCIDAD, ESPACIADO, Velas

VELA = {"epoch": "60", "open": "1", "high": "3", "low": "0.5", "close": "2"}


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

    return Velas(pedir, reloj, reloj.dormir), reloj, pedidos


def test_convierte_las_velas_y_pide_la_temporalidad_correcta():
    velas, _, pedidos = crear_velas()
    assert velas.ultimas("BOOM500", "15m") == [
        {"time": 60, "open": 1.0, "high": 3.0, "low": 0.5, "close": 2.0}
    ]
    assert pedidos[0]["granularity"] == 900 and pedidos[0]["end"] == "latest"


def test_la_cache_caduca_y_se_respeta_el_ritmo():
    velas, reloj, pedidos = crear_velas()
    velas.ultimas("BOOM500", "1m")
    velas.ultimas("BOOM500", "1m")
    assert len(pedidos) == 1
    velas.ultimas("CRASH500", "1m")  # Otra petición seguida: espera su turno.
    assert reloj.esperas[-1] == pytest.approx(ESPACIADO)
    reloj.ahora += CADUCIDAD
    velas.ultimas("BOOM500", "1m")
    assert len(pedidos) == 3


def test_rechaza_lo_desconocido_y_los_errores_de_deriv():
    velas, _, pedidos = crear_velas()
    for mal in (("OTRO", "1m"), ("BOOM500", "2m")):
        with pytest.raises(ValueError):
            velas.ultimas(*mal)
    assert not pedidos
    con_error, _, _ = crear_velas({"error": {"message": "no"}})
    with pytest.raises(ErrorDeriv):
        con_error.ultimas("BOOM500", "1m")


@pytest.fixture
def direccion():
    velas, _, _ = crear_velas()
    web = servidor.crear(velas, 0)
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
    assert "BOOM500" in json.loads(leer(direccion + "/api/opciones")[1])["indices"]
    estado, cuerpo = leer(direccion + "/api/velas?indice=BOOM500&temporalidad=1m")
    assert estado == 200 and json.loads(cuerpo)["velas"][0]["time"] == 60


def test_solo_es_una_api_y_no_atiende_a_otro_anfitrion(direccion):
    for ruta in ("/", "/../servidor.py"):
        assert leer(direccion + ruta)[0] == 404
    assert leer(direccion + "/api/velas?indice=X&temporalidad=1m")[0] == 400
    assert leer(direccion + "/api/opciones", "malo.example")[0] == 403


def test_si_deriv_falla_responde_502():
    velas, _, _ = crear_velas({"error": {"message": "caído"}})
    web = servidor.crear(velas, 0)
    threading.Thread(target=web.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{web.server_address[1]}/api/velas?indice=BOOM500&temporalidad=1m"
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
        url = f"http://127.0.0.1:{web.server_address[1]}/api/ficha?indice="
        estado, cuerpo = leer(url + "BOOM500&entrada=6000&stop=5995&objetivo=6010&lote=0.2")
        datos = json.loads(cuerpo)
        assert estado == 200 and datos["direccion"] == "compra" and datos["perdida"] > 1
        estado, cuerpo = leer(url + "BOOM500&entrada=6000&stop=5995&objetivo=6010&lote=0.3&saldo=100")
        datos = json.loads(cuerpo)
        assert (datos["lote"], datos["limite"]) == (0.3, 1.0) and datos["ganancia"] > 0
        for mala in ("BOOM500&entrada=1e308&stop=1&lote=190", "BOOM500&entrada=6000", "BOOM500&entrada=x&stop=1", "CRASH500&entrada=1&stop=2"):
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
        url = f"http://127.0.0.1:{web.server_address[1]}/api/dibujos?indice=BOOM500&temporalidad="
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
        url = f"http://127.0.0.1:{web.server_address[1]}/api/dibujos?indice=BOOM500&temporalidad=1m"
        hora, quince = json.loads(leer(url)[1])["tendencia"]
        assert (hora["direccion"], hora["fuerza"]) == ("lateral", 0.0)  # Solo las cuatro planas.
        assert quince["direccion"] is None  # Faltaría una vela para las cinco.
    finally:
        web.shutdown()
        web.server_close()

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
from nexa.servidor.cupos import GENERAL, HISTORICO, VENTANA
from nexa.servidor.velas_vivo import (
    CADUCIDAD,
    CADUCIDAD_PRECIO,
    REINTENTO_PRECIO,
    RESERVA,
    Velas,
)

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

    return Velas(SIMBOLOS, pedir, reloj, reloj.dormir, hora=reloj, lanzar=lambda tarea: tarea()), reloj, pedidos


def test_convierte_las_velas_y_pide_la_temporalidad_correcta():
    velas, _, pedidos = crear_velas()
    assert velas.ultimas("EURUSD", "15m") == [
        {"time": 60, "open": 1.0, "high": 3.0, "low": 0.5, "close": 2.0}
    ]
    assert pedidos[0]["ticks_history"] == "frxEURUSD"
    assert pedidos[0]["granularity"] == 900 and pedidos[0]["end"] == "latest"


def test_la_cache_caduca():
    velas, reloj, pedidos = crear_velas()
    velas.ultimas("EURUSD", "1m")
    velas.ultimas("EURUSD", "1m")
    assert len(pedidos) == 1
    reloj.ahora += CADUCIDAD
    velas.ultimas("EURUSD", "1m")
    assert len(pedidos) == 2 and not reloj.esperas  # Sin pausas fijas entre peticiones.


def test_las_velas_recientes_tienen_un_cupo_amplio():
    velas, reloj, pedidos = crear_velas()
    for _ in range(GENERAL):
        velas.ultimas("EURUSD", "1m", edad=0)
    assert not reloj.esperas
    velas.ultimas("EURUSD", "1m", edad=0)
    assert reloj.esperas == [pytest.approx(VENTANA)] and len(pedidos) == GENERAL + 1


def test_el_historial_largo_tiene_su_propio_cupo():
    velas, reloj, _ = crear_velas()
    for _ in range(HISTORICO):
        velas.ultimas("EURUSD", "1H")
        velas._cache.clear()  # Cada una entera: las incrementales van al cupo general.
    velas.ultimas("EURUSD", "15m")  # El otro cupo sigue libre.
    assert not reloj.esperas
    velas.ultimas("EURUSD", "4H")
    assert reloj.esperas == [pytest.approx(VENTANA)]


def test_un_rechazo_por_exceso_baja_el_ritmo_y_reintenta():
    reloj, respuestas = Reloj(), [{"error": {"code": "RateLimit"}}, {"candles": [VELA]}]
    velas = Velas(SIMBOLOS, lambda _: respuestas.pop(0), reloj, reloj.dormir, hora=reloj)
    assert velas.ultimas("EURUSD", "1m")[0]["close"] == 2.0
    assert reloj.esperas == [2.0]
    assert velas._cupos.libres("general", reloj()) == GENERAL // 2 - 2


def test_dos_que_piden_lo_mismo_a_la_vez_comparten_la_peticion():
    pedidos, suelta, pedido = [], threading.Event(), threading.Event()

    def pedir(mensaje):
        pedidos.append(mensaje["granularity"])
        pedido.set()
        assert suelta.wait(5)
        return {"candles": [VELA]}

    velas, listas = Velas(SIMBOLOS, pedir), []
    primero = threading.Thread(target=lambda: listas.append(velas.ultimas("EURUSD", "15m")))
    primero.start()
    assert pedido.wait(5)
    segundo = threading.Thread(target=lambda: velas.preparar("EURUSD", ("15m",)))
    segundo.start()
    segundo.join(0.2)
    assert segundo.is_alive()  # Espera la respuesta del primero.
    suelta.set()
    primero.join(5)
    segundo.join(5)
    assert pedidos == [900] and listas[0][0]["close"] == 2.0


def test_para_el_analisis_valen_hasta_que_cierra_la_vela():
    velas, reloj, pedidos = crear_velas()  # La última vela abrió en el segundo 60 y el reloj va por el 100.
    velas.al_dia("EURUSD", "1m")
    reloj.ahora = 119
    velas.al_dia("EURUSD", "1m")
    assert len(pedidos) == 1
    reloj.ahora = 120
    velas.al_dia("EURUSD", "1m")
    assert len(pedidos) == 2


def test_preparar_pide_solo_lo_que_falta():
    velas, _, pedidos = crear_velas()
    velas.ultimas("EURUSD", "1H")
    velas.preparar("EURUSD", ("15m", "1H", "15m"), actual="15m")
    assert [p["granularity"] for p in pedidos] == [3600, 900]


def test_rechaza_lo_desconocido_y_los_errores_de_deriv():
    velas, _, pedidos = crear_velas()
    for mal in (("OTRO", "1m"), ("EURUSD", "2m")):
        with pytest.raises(ValueError):
            velas.ultimas(*mal)
    assert not pedidos
    con_error, _, _ = crear_velas({"error": {"message": "no"}})
    with pytest.raises(ErrorDeriv):
        con_error.ultimas("EURUSD", "1m")


def test_los_precios_se_piden_todos_de_una_vez():
    velas, reloj, pedidos = crear_velas({"candles": [VELA, {**VELA, "close": "2.5"}]})
    primera = velas.precios()
    assert len(pedidos) == len(SIMBOLOS) and pedidos[0]["count"] == 2 and pedidos[0]["granularity"] == 86400
    assert primera[0] == {"mercado": "EURUSD", "precio": 2.5, "anterior": 2.0, "pendiente": False}
    velas.precios()
    assert len(pedidos) == len(SIMBOLOS)  # Con todos frescos no se pide nada más.
    reloj.ahora += CADUCIDAD_PRECIO
    velas.precios()
    assert len(pedidos) == 2 * len(SIMBOLOS)


def test_los_precios_no_esperan_a_deriv_y_dejan_sitio_al_grafico():
    tareas, pedidos = [], []
    reloj = Reloj()

    def pedir(mensaje):
        pedidos.append(mensaje)
        return {"candles": [VELA, VELA]}

    velas = Velas(SIMBOLOS, pedir, reloj, reloj.dormir, hora=reloj, lanzar=tareas.append)
    assert all(p["pendiente"] for p in velas.precios()) and not pedidos  # Contesta antes de pedir.
    velas.precios()
    assert len(tareas) == 1  # Mientras se renueva no se lanza otra vez.
    tareas.pop()()
    for _ in range(GENERAL - RESERVA - len(SIMBOLOS)):
        velas.ultimas("EURUSD", "1m", edad=0)
    reloj.ahora += CADUCIDAD_PRECIO - 1
    for _ in range(GENERAL - RESERVA):
        velas.ultimas("EURUSD", "1m", edad=0)
    reloj.ahora += 1
    velas.precios()
    assert not tareas  # La ventana está ocupada hasta la reserva: se sirve lo que había.


def test_un_mercado_que_falla_se_queda_sin_precio_y_se_reintenta_pronto():
    velas, reloj, pedidos = crear_velas({"error": {"message": "no"}})
    primero = velas.precios()[0]
    velas.precios()
    assert primero == {"mercado": "EURUSD", "precio": None, "anterior": None, "pendiente": False}
    assert len(pedidos) == len(SIMBOLOS)
    reloj.ahora += REINTENTO_PRECIO
    velas.precios()
    assert len(pedidos) == 2 * len(SIMBOLOS)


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


def test_solo_se_piden_los_precios_que_se_miran():
    velas, _, pedidos = crear_velas({"candles": [VELA, VELA]})
    respuesta = velas.precios(["XAUUSD", "NO EXISTE", "XAUUSD"])
    assert [p["mercado"] for p in respuesta] == ["XAUUSD"]
    assert [m["ticks_history"] for m in pedidos] == ["frxXAUUSD"]


def test_los_sinteticos_se_juntan_con_los_mercados_solo_en_la_api():
    config = {"mercados": {"EURUSD": {}}, "sinteticos": {"Boom 500": {"grupo": "boom"}}}
    assert list(servidor.con_sinteticos(config)["mercados"]) == ["EURUSD", "Boom 500"]
    assert list(config["mercados"]) == ["EURUSD"]


def vela(hora, cierre=2):
    return {**VELA, "epoch": str(hora), "close": str(cierre)}


def test_al_caducar_solo_pide_las_velas_que_faltan_y_las_junta():
    lotes = [[vela(0), vela(60)], [vela(60, 2.5), vela(120, 3)]]
    pedidos, reloj = [], Reloj()

    def pedir(mensaje):
        pedidos.append(mensaje["count"])
        return {"candles": lotes.pop(0)}

    velas = Velas(SIMBOLOS, pedir, reloj, reloj.dormir, hora=reloj)
    velas.ultimas("EURUSD", "1m")
    reloj.ahora = 130
    juntas = velas.ultimas("EURUSD", "1m")
    assert pedidos == [1000, 3]
    assert [(v["time"], v["close"]) for v in juntas] == [(0, 2.0), (60, 2.5), (120, 3.0)]


def test_si_queda_un_hueco_se_pide_todo_otra_vez():
    lotes = [[vela(0)], [vela(600)], [vela(540), vela(600)]]
    pedidos, reloj = [], Reloj()

    def pedir(mensaje):
        pedidos.append(mensaje["count"])
        return {"candles": lotes.pop(0)}

    velas = Velas(SIMBOLOS, pedir, reloj, reloj.dormir, hora=reloj)
    velas.ultimas("EURUSD", "1m")
    reloj.ahora = 610
    assert [v["time"] for v in velas.ultimas("EURUSD", "1m")] == [540, 600]
    assert pedidos == [1000, 12, 1000]


def test_guarda_como_mucho_las_combinaciones_usadas_hace_poco(monkeypatch):
    monkeypatch.setattr("nexa.servidor.velas_vivo.MAXIMO_GUARDADAS", 2)
    velas, _, _ = crear_velas()
    for marco in ("1m", "5m", "1m", "15m"):
        velas.ultimas("EURUSD", marco, edad=10)
    assert list(velas._cache) == [("EURUSD", "1m"), ("EURUSD", "15m")]


def test_la_precarga_no_gasta_lo_que_queda_del_historial():
    velas, _, _ = crear_velas()
    for _ in range(HISTORICO - 10):
        velas.ultimas("EURUSD", "1H")
        velas._cache.clear()
    assert velas.ultimas("XAUUSD", "4H", precarga=True) == []
    assert velas.ultimas("XAUUSD", "15m", precarga=True)  # El otro cupo no se ve afectado.
    assert velas.ultimas("XAUUSD", "4H")


def test_la_api_manda_solo_lo_nuevo_si_se_le_dice_desde_donde(direccion):
    base = direccion + "/api/velas?mercado=EURUSD&temporalidad=1m"
    assert json.loads(leer(base + "&desde=60")[1]) == {
        "velas": [{"time": 60, "open": 1.0, "high": 3.0, "low": 0.5, "close": 2.0}], "parcial": True
    }
    assert "parcial" not in json.loads(leer(base + "&desde=0")[1])  # Más antiguo que lo guardado.


class Flujo:
    def __init__(self):
        self.seguidos, self.dejados = set(), []

    def seguir(self, simbolo):
        self.seguidos.add(simbolo)

    def dejar(self, simbolo):
        self.seguidos.discard(simbolo)
        self.dejados.append(simbolo)

    def activo(self, simbolo):
        return simbolo in self.seguidos


def en_vivo():
    """Una vela de 1m que abrió en el segundo 60, ya seguida en vivo."""
    reloj, flujo, pedidos = Reloj(), Flujo(), []

    def pedir(mensaje):
        pedidos.append(mensaje["count"])
        return {"candles": [vela(60)]}

    velas = Velas(SIMBOLOS, pedir, reloj, reloj.dormir, hora=reloj, lanzar=lambda t: t(), flujo=flujo)
    velas.interesa(["EURUSD"])
    flujo.al_tick("frxEURUSD", 100, 2.0)
    velas.ultimas("EURUSD", "1m")
    return velas, reloj, flujo, pedidos


def test_cada_precio_mueve_la_vela_sin_volver_a_pedirla():
    velas, reloj, flujo, pedidos = en_vivo()
    reloj.ahora += CADUCIDAD + 1
    flujo.al_tick("frxEURUSD", 105, 4.0)
    ultima = velas.ultimas("EURUSD", "1m")[-1]
    assert (ultima["high"], ultima["low"], ultima["close"]) == (4.0, 0.5, 4.0) and pedidos == [1000]


def test_al_cerrar_una_vela_se_abre_otra_y_se_comprueba_con_la_oficial():
    velas, reloj, flujo, pedidos = en_vivo()
    reloj.ahora = 121
    flujo.al_tick("frxEURUSD", 121, 5.0)
    assert velas._cache["EURUSD", "1m"][1][-1] == {"time": 120, "open": 5.0, "high": 5.0, "low": 5.0, "close": 5.0}
    velas.al_dia("EURUSD", "1m")
    assert pedidos == [1000, 2]


def test_con_un_hueco_no_se_inventan_velas():
    velas, _, flujo, _ = en_vivo()
    flujo.al_tick("frxEURUSD", 600, 5.0)
    assert [v["time"] for v in velas._cache["EURUSD", "1m"][1]] == [60]
    assert ("EURUSD", "1m") in velas._por_confirmar


def test_tras_perder_el_precio_se_vuelve_a_pedir():
    velas, reloj, flujo, pedidos = en_vivo()
    flujo.al_perder("frxEURUSD")
    reloj.ahora += CADUCIDAD
    velas.ultimas("EURUSD", "1m")
    assert len(pedidos) == 2


def test_deja_de_seguir_lo_que_ya_no_se_mira():
    velas, reloj, flujo, _ = en_vivo()
    reloj.ahora += 16
    velas.interesa(["XAUUSD", "NO EXISTE"])
    assert flujo.seguidos == {"frxXAUUSD"} and flujo.dejados == ["frxEURUSD"]

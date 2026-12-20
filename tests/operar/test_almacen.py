"""Pruebas del almacén en Supabase (simulado), del turno y de los botones."""

import http.client
import json
import threading
import urllib.error
import urllib.request
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit

import pytest

from nexa.operar import almacen, botones, registro
from nexa.operar.seguridad import Bloqueo
from tests.operar.test_bucle import CONFIG, Cuenta, bucle


class Base:
    """Lo justo de la API REST de Supabase, en memoria."""

    def __init__(self):
        self.registro, self.estado, self.informes, self.turno = [], {}, [], None
        self.caida, self.cabeceras = False, []

    def __call__(self, peticion):
        if self.caida:
            raise urllib.error.URLError("sin red")
        self.cabeceras.append(dict(peticion.header_items()))
        partes = urlsplit(peticion.full_url)
        ruta, consulta = partes.path.removeprefix("/rest/v1/"), dict(parse_qsl(partes.query))
        metodo, cuerpo = peticion.get_method(), json.loads(peticion.data or "null")
        salida = None
        if ruta == "operar_registro" and metodo == "POST":
            self.registro += cuerpo
        elif ruta == "operar_registro":
            salida = self.registro[int(consulta["offset"]):][: int(consulta["limit"])]
        elif ruta == "operar_estado" and metodo == "POST":
            self.estado[cuerpo["clave"]] = cuerpo["valor"]
        elif ruta == "operar_estado":
            clave = consulta["clave"].removeprefix("eq.")
            if metodo == "DELETE":
                self.estado.pop(clave, None)
            else:
                salida = [{"valor": self.estado[clave]}] if clave in self.estado else []
        elif ruta == "operar_informes" and metodo == "POST":
            self.informes.append(cuerpo)
        elif ruta == "operar_informes":
            salida = [{"texto": i["texto"]} for i in self.informes]
        elif ruta == "rpc/operar_tomar_cerrojo":
            if self.turno in (None, cuerpo["p_dueno"]):
                self.turno = cuerpo["p_dueno"]
            salida = self.turno == cuerpo["p_dueno"]
        elif ruta == "operar_cerrojo" and consulta["dueno"] == f"eq.{self.turno}":
            self.turno = None
        return b"" if salida is None else json.dumps(salida).encode()


def supabase(tmp_path, base, clave="sb_secret_x"):
    return almacen.Supabase("https://p.supabase.co", clave, tmp_path, enviar=base)


def test_la_clave_nueva_no_va_como_portador_y_la_antigua_si(tmp_path):
    base = Base()
    supabase(tmp_path, base).parado()
    supabase(tmp_path, base, "eyJ.jwt").parado()
    assert "Authorization" not in base.cabeceras[0] and base.cabeceras[1]["Authorization"] == "Bearer eyJ.jwt"


@pytest.mark.parametrize("url", ["http://p.supabase.co", "https://p.supabase.co.otro.es", ""])
def test_la_clave_de_servicio_solo_va_a_supabase(tmp_path, monkeypatch, url):
    for clave in almacen.CLAVES:
        monkeypatch.delenv(clave, raising=False)
    (tmp_path / ".env").write_text(f"NEXA_ALMACEN=supabase\nSUPABASE_URL={url}\nSUPABASE_SERVICE_ROLE_KEY=x\n",
                                   encoding="utf-8")
    with pytest.raises(Bloqueo):
        almacen.abrir(tmp_path, CONFIG)


def test_el_reinicio_reconstruye_el_estado_y_no_repite_ordenes(tmp_path):
    base = Base()
    primero = bucle(tmp_path)
    primero.almacen = supabase(tmp_path, base)
    primero.ciclo()
    assert [f["tipo"] for f in base.registro].count("orden") == 4
    # Disco borrado y proceso nuevo: solo quedan Supabase y las posiciones de Binance.
    segundo = bucle(tmp_path / "otro", primero.cuentas["contado"], primero.cuentas["futuros"])
    segundo.almacen = supabase(tmp_path / "otro", base)
    segundo.ciclo()
    assert len(segundo.cuentas["contado"].enviadas) == 2
    assert [f["tipo"] for f in base.registro].count("saldo") == 1
    desde = datetime(2026, 1, 1, tzinfo=UTC)
    assert len(segundo.almacen.leer("financiacion", desde)) == len(base.registro)


def test_sin_el_turno_no_se_envia_nada(tmp_path):
    base = Base()
    base.turno = "otro-equipo"
    b = bucle(tmp_path)
    b.almacen = supabase(tmp_path, base)
    b.ciclo()
    assert b.cuentas["contado"].enviadas == []
    assert base.registro[-1]["datos"]["motivo"] == "otro_nexa"


def test_la_parada_de_supabase_detiene_el_bucle(tmp_path):
    base = Base()
    supabase(tmp_path, base).parar()
    b = bucle(tmp_path)
    b.almacen = supabase(tmp_path, base)
    b.ciclo()
    assert b.cuentas["contado"].enviadas == []


class SeCae(Cuenta):
    """La base de datos se cae justo después de la primera orden."""

    def __init__(self, base):
        super().__init__(5000)
        self.base = base

    def enviar(self, *args, **kwargs):
        hecho = super().enviar(*args, **kwargs)
        self.base.caida = True
        return hecho


def test_si_supabase_se_cae_no_abre_mas_deshace_y_no_pierde_el_registro(tmp_path):
    base = Base()
    b = bucle(tmp_path, contado=SeCae(base))
    b.almacen = supabase(tmp_path, base)
    b.ciclo()
    assert b.cuentas["futuros"].enviadas == []
    assert b.cuentas["contado"].libro == {"BTCUSDT": 0}  # Reducir sí se puede: ninguna pata queda sola.
    base.caida = False
    b.almacen.anotar("financiacion", 0, "saldo", saldo=1)
    assert [f["tipo"] for f in base.registro].count("orden") == 2


@pytest.fixture(autouse=True)
def sin_esperas(monkeypatch):
    """El botón de parada espera unos segundos entre vueltas; aquí no hay nada que esperar."""
    cerrar = botones.parada.cerrar_todo
    monkeypatch.setattr(botones.parada, "cerrar_todo", lambda abiertas, **k: cerrar(abiertas, dormir=lambda s: None, **k))


def test_parar_avisa_si_no_puede_marcar_en_supabase(tmp_path, monkeypatch):
    base = Base()
    base.caida = True
    monkeypatch.setattr(almacen, "abrir", lambda *a: supabase(tmp_path, base))
    monkeypatch.setattr(botones.cuentas, "abrir", lambda *a, **k: {})
    assert "puede volver a abrir" in botones.parar(tmp_path, CONFIG)
    assert "sigue parada" in botones.reanudar(tmp_path, CONFIG)
    assert (tmp_path / "datos" / "operar" / "PARAR").exists()


@pytest.mark.parametrize("como", ["lo_toma_otro", "caduca_sin_verlo"])
def test_al_recuperar_el_turno_se_relee_el_estado(tmp_path, como):
    base, ahora = Base(), [0.0]
    a = almacen.Supabase("https://p.supabase.co", "sb_secret_x", tmp_path, enviar=base, reloj=lambda: ahora[0])
    assert a.tomar("a", 180)
    a.guardar_estado({"de": "a"})
    base.turno, base.estado["estado"] = "b", {"de": "b"}
    if como == "lo_toma_otro":
        assert not a.tomar("a", 180)
        a.guardar_estado({"de": "a"})  # Sin turno no pisa nada.
        assert base.estado["estado"] == {"de": "b"}
    base.turno = None
    ahora[0] = 1000
    assert a.tomar("a", 180) and a.estado() == {"de": "b"}


def test_la_clave_no_sigue_una_redireccion(tmp_path):
    visitas = []

    class Redirige(BaseHTTPRequestHandler):
        def do_GET(self):
            visitas.append(self.path)
            self.send_response(302)
            self.send_header("Location", "/otro")
            self.end_headers()

        def log_message(self, *args):
            pass

    web = ThreadingHTTPServer(("127.0.0.1", 0), Redirige)
    threading.Thread(target=web.serve_forever, daemon=True).start()
    try:
        guardado = almacen.Supabase(f"http://127.0.0.1:{web.server_port}", "sb_secret_x", tmp_path)
        with pytest.raises(almacen.ErrorAlmacen, match="302"):
            guardado.parado()
    finally:
        web.shutdown()
    assert len(visitas) == 1


@pytest.mark.parametrize("respuesta", [http.client.IncompleteRead(b""), b"", b'{"message": "raro"}'])
def test_una_respuesta_rota_no_impide_parar(tmp_path, monkeypatch, respuesta):
    def rota(peticion):
        if isinstance(respuesta, Exception):
            raise respuesta
        return respuesta

    guardado = almacen.Supabase("https://p.supabase.co", "sb_secret_x", tmp_path, enviar=rota)
    with pytest.raises(almacen.ErrorAlmacen):
        guardado.parado()
    abiertas = []
    monkeypatch.setattr(almacen, "abrir", lambda *a: guardado)
    monkeypatch.setattr(botones.cuentas, "abrir", lambda *a, **k: abiertas.append(1) or {})
    botones.parar(tmp_path, CONFIG)
    assert abiertas == [1]


def test_parar_en_modo_archivo_avisa_de_que_no_detiene_al_de_la_nube(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("NEXA_ALMACEN", raising=False)
    monkeypatch.setattr(botones.cuentas, "abrir", lambda *a, **k: {})
    assert botones.parar(tmp_path, CONFIG) is None
    assert "solo vale en este equipo" in capsys.readouterr().out


@pytest.mark.parametrize("donde", ["supabase", "archivo"])
def test_el_informe_recoge_una_sola_vez_las_ordenes_antiguas(tmp_path, donde):
    guardado = supabase(tmp_path, Base()) if donde == "supabase" else almacen.Archivo(tmp_path)
    ahora = 1_800_000_000.0
    orden = {"cuenta": "contado", "simbolo": "BTCUSDT", "cantidad": 1, "precio": 100.0, "deslizamiento_pb": None,
             "comision_usdt": 0.1}
    guardado.anotar("financiacion", ahora - 30 * 86400, "orden", id="vieja", **orden)
    guardado.anotar("financiacion", ahora - 3600, "orden", id="nueva", **orden)
    primero = registro.informe_semanal(guardado, CONFIG, ahora)
    assert "Órdenes: 2" in primero and "1 son anteriores" in primero and "contado:BTCUSDT:vieja" in primero
    segundo = registro.informe_semanal(guardado, CONFIG, ahora + 7200)
    assert "Órdenes: 1" in segundo and "anteriores" not in segundo


@pytest.mark.parametrize("caida", [False, True])
def test_parar_anota_lo_que_cierra_y_cierra_aunque_no_pueda_anotar(tmp_path, monkeypatch, caida):
    base = Base()
    contado = Cuenta(5000, {"BTCUSDT": 2.0})
    guardado = supabase(tmp_path, base)
    monkeypatch.setattr(almacen, "abrir", lambda *a: guardado)
    monkeypatch.setattr(botones.cuentas, "abrir", lambda *a, **k: {"contado": contado})
    base.caida = caida
    botones.parar(tmp_path, CONFIG)
    assert contado.libro == {"BTCUSDT": 0}
    if not caida:
        fila = base.registro[-1]
        assert (fila["candidata"], fila["tipo"], fila["datos"]["origen"]) == ("financiacion", "orden", "parar")
        assert fila["datos"]["lado"] == "SELL" and fila["datos"]["comision_usdt"] == 0.01
        assert fila["datos"]["deslizamiento_pb"] == pytest.approx(-10)
        assert (fila["datos"]["referencia"], fila["datos"]["precio_esperado"]) == ("posterior", 100.0)


def test_dos_ordenes_con_el_mismo_numero_en_otro_simbolo_no_se_confunden(tmp_path):
    guardado = almacen.Archivo(tmp_path)
    ahora = 1_800_000_000.0
    orden = {"cuenta": "contado", "cantidad": 1, "precio": 100.0, "deslizamiento_pb": None, "comision_usdt": 0.1}
    guardado.anotar("financiacion", ahora - 3600, "orden", id="7", simbolo="BTCUSDT", **orden)
    registro.informe_semanal(guardado, CONFIG, ahora)
    guardado.anotar("financiacion", ahora - 30 * 86400, "orden", id="7", simbolo="ETHUSDT", **orden)
    assert "1 son anteriores" in registro.informe_semanal(guardado, CONFIG, ahora + 7200)

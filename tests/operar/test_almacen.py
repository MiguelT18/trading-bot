"""Pruebas del almacén en Supabase (simulado), del turno y de los botones."""

import json
import urllib.error
from datetime import UTC, datetime
from urllib.parse import parse_qsl, urlsplit

import pytest

from nexa.operar import almacen, botones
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
        elif ruta == "operar_informes":
            self.informes.append(cuerpo)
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


def test_parar_avisa_si_no_puede_marcar_en_supabase(tmp_path, monkeypatch):
    base = Base()
    base.caida = True
    monkeypatch.setattr(almacen, "abrir", lambda *a: supabase(tmp_path, base))
    monkeypatch.setattr(botones.cuentas, "abrir", lambda *a, **k: {})
    assert "puede volver a abrir" in botones.parar(tmp_path, CONFIG)
    assert "sigue parada" in botones.reanudar(tmp_path, CONFIG)
    assert (tmp_path / "datos" / "operar" / "PARAR").exists()

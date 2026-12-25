"""Pruebas de la lista de espera: éxito, error, correo repetido, campo trampa y límite de envíos."""

import json
import threading
import urllib.error

import pytest

from nexa.cuenta.lista import TOPE_TOTAL, TOPE_VISITANTE, Lista
from nexa.cuenta.supabase import ErrorCuenta, Supabase
from nexa.servidor import api as servidor
from nexa.servidor.cuenta_api import Cuenta
from tests.cuenta.falso import CLAVE_PUBLICA, URL
from tests.cuenta.test_api_cuenta import pedir
from tests.servidor.test_servidor import crear_velas


class Tabla:
    """La tabla `solicitudes`: solo admite insertar y tiene un correo pendiente como mucho."""

    def __init__(self, fallo: int | None = None):
        self.filas, self.cabeceras, self.fallo = [], [], fallo

    def __call__(self, peticion):
        assert (peticion.get_method(), peticion.full_url) == ("POST", f"{URL}/rest/v1/solicitudes")
        self.cabeceras.append(dict(peticion.header_items()))
        fila = json.loads(peticion.data)
        repetido = any(f["correo"] == fila["correo"] for f in self.filas)
        if self.fallo or repetido:
            raise urllib.error.HTTPError(peticion.full_url, self.fallo or 409, "no", {}, None)
        self.filas.append(fila)
        return b""


def crear(tabla, reloj=lambda: 0.0):
    return Lista(Supabase(URL, CLAVE_PUBLICA, tabla), reloj)


DATOS = {"nombre": "  Ana   Pérez ", "correo": " Ana@Ejemplo.COM ", "web": ""}


def test_inserta_normalizado_y_sin_sesion():
    tabla = Tabla()
    crear(tabla).apuntar(DATOS, "a")
    assert tabla.filas == [{"nombre_completo": "Ana Pérez", "correo": "ana@ejemplo.com"}]
    assert "Authorization" not in tabla.cabeceras[0]  # Entra como público: las reglas solo le dejan insertar.


def test_un_correo_repetido_no_se_distingue_ni_se_duplica():
    tabla = Tabla()
    lista = crear(tabla)
    assert lista.apuntar(DATOS, "a") is None
    assert lista.apuntar({**DATOS, "correo": "ANA@ejemplo.com"}, "a") is None
    assert len(tabla.filas) == 1


def test_el_campo_trampa_no_inserta():
    tabla = Tabla()
    assert crear(tabla).apuntar({**DATOS, "web": "http://spam"}, "bot") is None
    assert tabla.filas == []


@pytest.mark.parametrize("cambio", [
    {"nombre": ""}, {"nombre": "   "}, {"nombre": "a" * 121}, {"nombre": "a\x00b"}, {"nombre": 7},
    {"correo": "ana"}, {"correo": "ana@ejemplo"}, {"correo": "a b@c.com"}, {"correo": "a" * 250 + "@c.com"},
    {"correo": None},
])
def test_rechaza_datos_malos_sin_insertar(cambio):
    tabla = Tabla()
    with pytest.raises(ErrorCuenta) as error:
        crear(tabla).apuntar({**DATOS, **cambio}, "a")
    assert error.value.estado == 400 and tabla.filas == []


def test_limite_por_visitante_y_total():
    ahora = [0.0]
    lista = crear(Tabla(), lambda: ahora[0])
    for n in range(TOPE_VISITANTE):
        lista.apuntar({**DATOS, "correo": f"a{n}@c.com"}, "uno")
    with pytest.raises(ErrorCuenta) as error:
        lista.apuntar(DATOS, "uno")
    assert error.value.estado == 429
    for n in range(TOPE_TOTAL - TOPE_VISITANTE):
        lista.apuntar({**DATOS, "correo": f"b{n}@c.com"}, f"otro{n}")
    with pytest.raises(ErrorCuenta):
        lista.apuntar(DATOS, "uno-mas")
    ahora[0] = 3600.0
    lista.apuntar(DATOS, "uno")


def test_un_fallo_de_supabase_no_cuenta_nada_de_dentro():
    with pytest.raises(ErrorCuenta) as error:
        crear(Tabla(fallo=500)).apuntar(DATOS, "a")
    assert error.value.estado == 502 and str(error.value) == "No se pudo enviar. Vuelve a intentarlo en un momento."


def test_la_ruta_se_usa_sin_sesion_y_solo_desde_este_equipo():
    tabla = Tabla()
    web = servidor.crear(crear_velas()[0], 0, cuenta=Cuenta(Supabase(URL, CLAVE_PUBLICA, tabla)))
    threading.Thread(target=web.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{web.server_address[1]}"
        assert pedir(url, "/api/solicitud", DATOS)[:2] == (200, {})
        assert pedir(url, "/api/solicitud", DATOS)[:2] == (200, {})  # Repetido: la misma respuesta.
        ajeno = {"Origin": "http://atacante.example", "Content-Type": "application/json"}
        assert pedir(url, "/api/solicitud", DATOS, cabeceras=ajeno)[0] == 403
        assert len(tabla.filas) == 1
    finally:
        web.shutdown()
        web.server_close()

"""Pruebas de «Tu cuenta»: nombre, usuario, contraseña y foto, con un Supabase de mentira."""

import base64

import pytest

from nexa.cuenta import foto as fotos
from nexa.cuenta.recordadas import Recordadas
from nexa.cuenta.registro import leer_operacion
from nexa.cuenta.sesiones import Sesiones
from nexa.cuenta.supabase import ErrorCuenta, Supabase
from nexa.servidor import cuenta_api
from tests.cuenta.falso import CLAVE_PUBLICA, URL, Falso

FOTO = fotos.PREFIJO + base64.b64encode(b"\xff\xd8\xff\xe0 una foto").decode()


@pytest.fixture
def falso():
    return Falso()


@pytest.fixture
def sesiones(falso):
    return Sesiones(Supabase(URL, CLAVE_PUBLICA, falso), lambda: 1000.0)


@pytest.fixture
def clave(sesiones):
    return sesiones.entrar("e000001", "Abcd-111")[0]


def test_cambiar_el_nombre(sesiones, clave, falso):
    assert sesiones.cambiar_nombre(clave, "  Miguel   Terán ").nombre == "Miguel Terán"
    assert falso.nombres["e000001"] == "Miguel Terán"
    for mal in ("", "   ", "x" * 61, None):
        with pytest.raises(ErrorCuenta, match="nombre"):
            sesiones.cambiar_nombre(clave, mal)


def test_cambiar_el_usuario_pide_la_contrasena_y_sirve_para_entrar(sesiones, clave):
    with pytest.raises(ErrorCuenta, match="no es correcta") as fallo:
        sesiones.cambiar_usuario(clave, "miguel", "mala")
    assert fallo.value.estado == 400  # Un 401 sacaría de la app.
    assert sesiones.cambiar_usuario(clave, " Miguel ", "Abcd-111").usuario == "miguel"
    assert sesiones.de(clave).usuario == "miguel"
    sesiones.entrar("miguel", "Abcd-111")
    with pytest.raises(ErrorCuenta, match="incorrectos"):
        sesiones.entrar("e000001", "Abcd-111")


def test_un_usuario_cogido_o_raro_no_se_acepta(sesiones, clave):
    with pytest.raises(ErrorCuenta, match="cogido") as fallo:
        sesiones.cambiar_usuario(clave, "e000002", "Abcd-111")
    assert fallo.value.estado == 409 and sesiones.de(clave).usuario == "e000001"
    for mal in ("ab", "con espacio", "a@b.com", "ñandú", "x" * 31, None):
        with pytest.raises(ErrorCuenta, match="El usuario"):
            sesiones.cambiar_usuario(clave, mal, "Abcd-111")


def test_cambiar_la_contrasena_cierra_las_demas_sesiones(sesiones, clave, falso):
    for actual, nueva, motivo in (("mala", "Nueva-12345", "no es correcta"), ("Abcd-111", "corta", "de 8 a 72"),
                                  ("Abcd-111", "Abcd-111", "igual")):
        with pytest.raises(ErrorCuenta, match=motivo):
            sesiones.cambiar_contrasena(clave, actual, nueva)
    sesiones.cambiar_contrasena(clave, "Abcd-111", "Nueva-12345")
    assert falso.usuarios["e000001"] == "Nueva-12345" and sesiones.de(clave)
    assert any(ruta == "/auth/v1/logout" for _, ruta, _ in falso.pedidas)


def test_probar_contrasenas_tambien_tiene_freno_aqui(sesiones, clave):
    for _ in range(5):
        with pytest.raises(ErrorCuenta, match="no es correcta"):
            sesiones.cambiar_contrasena(clave, "mala", "Nueva-12345")
    with pytest.raises(ErrorCuenta, match="Demasiados"):
        sesiones.cambiar_contrasena(clave, "Abcd-111", "Nueva-12345")


def test_la_foto_se_guarda_se_cambia_y_se_quita(sesiones, clave, falso):
    token = sesiones.de(clave).token
    assert fotos.leer(sesiones.supabase, token) is None
    fotos.guardar(sesiones.supabase, token, FOTO)
    fotos.guardar(sesiones.supabase, token, FOTO)
    assert fotos.leer(sesiones.supabase, token) == FOTO and len(falso.tablas["perfiles"]) == 1
    fotos.guardar(sesiones.supabase, token, None)
    assert fotos.leer(sesiones.supabase, token) is None


@pytest.mark.parametrize("mal", [
    "https://atacante.example/foto.jpg", "data:image/svg+xml;base64,PHN2Zz4=", fotos.PREFIJO + "no es base64",
    fotos.PREFIJO + base64.b64encode(b"<svg>").decode(), fotos.PREFIJO + "A" * fotos.MAXIMO, 3,
])
def test_solo_un_jpeg_pequeno(mal):
    with pytest.raises(ErrorCuenta, match="foto"):
        fotos.validar(mal)


def test_sin_la_migracion_la_cuenta_se_ve_y_los_cambios_dicen_que_falta(falso):
    falso.sin_migracion = True
    cuenta = cuenta_api.Cuenta(Supabase(URL, CLAVE_PUBLICA, falso))
    cookie = f"{cuenta_api.COOKIE}={cuenta.sesiones.entrar('e000001', 'Abcd-111')[0]}"

    def pedir(metodo, ruta, cuerpo=b"{}"):
        return cuenta_api.atender(cuenta, metodo, ruta, cuerpo, cookie, lambda d: d)[:2]

    assert pedir("GET", "/api/cuenta") == (200, {"usuario": "e000001", "nombre": "Persona e000001", "foto": None})
    estado, respuesta = pedir("POST", "/api/cuenta/usuario", b'{"usuario": "miguel", "contrasena": "Abcd-111"}')
    assert estado == 503 and "0005_cuenta.sql" in respuesta["error"]


def test_cambiar_la_contrasena_saca_tambien_de_aqui_a_las_otras_sesiones(falso, tmp_path):
    recordadas = Recordadas(tmp_path / "sesiones.json")
    sesiones = Sesiones(Supabase(URL, CLAVE_PUBLICA, falso), lambda: 1000.0, recordadas)
    clave = sesiones.entrar("e000001", "Abcd-111", recordar=True)[0]
    otra = sesiones.entrar("e000001", "Abcd-111")[0]
    recordada = sesiones.entrar("e000001", "Abcd-111", recordar=True)[0]
    ajena = sesiones.entrar("e000002", "Efgh-222", recordar=True)[0]
    sesiones.cambiar_contrasena(clave, "Abcd-111", "Nueva-12345")
    assert sesiones.de(clave) and sesiones.de(ajena)
    assert sesiones.de(otra) is None and sesiones.de(recordada) is None
    reiniciada = Sesiones(Supabase(URL, CLAVE_PUBLICA, falso), lambda: 1000.0, recordadas)
    assert reiniciada.de(recordada) is None and reiniciada.de(clave) and reiniciada.de(ajena)


def test_las_otras_sesiones_ven_el_usuario_y_el_nombre_nuevos(sesiones, clave):
    otra = sesiones.entrar("e000001", "Abcd-111")[0]
    sesiones.cambiar_nombre(clave, "Miguel")
    sesiones.cambiar_usuario(clave, "miguel", "Abcd-111")
    assert (sesiones.de(otra).usuario, sesiones.de(otra).nombre) == ("miguel", "Miguel")


def test_el_freno_es_de_cada_usuario_y_tiene_un_tope_entre_todos(sesiones):
    def probar(usuario, contrasena="mala"):
        with pytest.raises(ErrorCuenta) as fallo:
            sesiones.entrar(usuario, contrasena)
        return fallo.value.estado

    assert [probar("e000001") for _ in range(6)] == [401] * 5 + [429]
    sesiones.entrar("e000002", "Efgh-222")  # Los fallos de otro no le frenan.
    assert [probar(f"nadie{n}") for n in range(15)] == [401] * 15
    assert probar("e000002", "Efgh-222") == 429


def test_una_temporalidad_que_no_es_texto_se_rechaza():
    with pytest.raises(ErrorCuenta, match="Temporalidad"):
        leer_operacion({"mercado": "BTCUSD", "temporalidad": []}, {"BTCUSD": {}}, {"1H": 3600})

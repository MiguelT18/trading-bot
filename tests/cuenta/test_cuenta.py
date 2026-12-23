"""Pruebas del acceso, del registro y del perfil, con un Supabase de mentira."""

import base64
import json
import urllib.error

import pytest

from nexa.cuenta import perfil
from nexa.cuenta.recordadas import Recordadas
from nexa.cuenta.registro import Registro, leer_operacion
from nexa.cuenta.sesiones import DURACION, Sesiones
from nexa.cuenta.supabase import ErrorCuenta, Supabase
from tests.cuenta.falso import CLAVE_PUBLICA, URL, Falso


def jwt(rol):
    medio = base64.urlsafe_b64encode(json.dumps({"role": rol}).encode()).decode().rstrip("=")
    return f"eyJh.{medio}.firma"


@pytest.fixture
def falso():
    return Falso()


@pytest.fixture
def ahora():
    return [1000.0]


@pytest.fixture
def sesiones(falso, ahora):
    return Sesiones(Supabase(URL, CLAVE_PUBLICA, falso), lambda: ahora[0])


def operacion(**cambios):
    base = {"mercado": "EURUSD", "temporalidad": "15m", "entrada": 1.10, "stop": 1.09, "objetivo": 1.13, "lote": 0.1}
    return {**base, **cambios}


@pytest.mark.parametrize("clave", ["", "sb_secret_abc", jwt("service_role")])
def test_la_clave_de_servicio_se_rechaza(clave):
    with pytest.raises(ValueError, match="pública"):
        Supabase(URL, clave)


def test_la_clave_publica_antigua_vale_y_la_url_debe_ser_de_supabase():
    Supabase(URL, jwt("anon"))
    for url in ("http://prueba.supabase.co", "https://atacante.example", ""):
        with pytest.raises(ValueError, match="SUPABASE_URL"):
            Supabase(url, CLAVE_PUBLICA)


def test_entrar_usa_el_correo_interno_y_guarda_los_tokens_aqui(sesiones, falso):
    identificador, sesion = sesiones.entrar(" E000001 ", "Abcd-111")
    assert (sesion.usuario, sesion.nombre) == ("e000001", "Persona e000001")
    assert sesion.token not in identificador and sesiones.de(identificador) == sesion
    assert sesiones.de("otro") is None and sesiones.de(None) is None


def test_una_contrasena_mala_no_entra_y_tras_cinco_hay_que_esperar(sesiones, ahora, falso):
    for _ in range(5):
        with pytest.raises(ErrorCuenta, match="incorrectos"):
            sesiones.entrar("e000001", "mala")
    with pytest.raises(ErrorCuenta, match="Demasiados"):
        sesiones.entrar("e000001", "Abcd-111")
    assert len(falso.pedidas) == 5
    ahora[0] += 61
    sesiones.entrar("e000001", "Abcd-111")


@pytest.mark.parametrize("usuario", ["a@b.com", "x" * 61, ""])
def test_un_usuario_raro_no_llega_a_supabase(sesiones, falso, usuario):
    with pytest.raises(ErrorCuenta):
        sesiones.entrar(usuario, "Abcd-111")
    assert falso.pedidas == []


def test_el_token_se_renueva_antes_de_caducar_y_la_sesion_termina(sesiones, ahora, falso):
    identificador, _ = sesiones.entrar("e000001", "Abcd-111")
    ahora[0] += 3600 - 30
    assert sesiones.de(identificador) and falso.refrescos == 1
    ahora[0] += DURACION
    assert sesiones.de(identificador) is None


def test_salir_olvida_la_sesion_aunque_supabase_falle(sesiones, falso):
    identificador, _ = sesiones.entrar("e000001", "Abcd-111")
    falso.fallar = OSError("sin red")
    sesiones.salir(identificador)
    assert sesiones.de(identificador) is None


def test_los_errores_no_llevan_claves_ni_tokens(sesiones, falso):
    falso.fallar = OSError(CLAVE_PUBLICA)
    with pytest.raises(ErrorCuenta) as error:
        sesiones.entrar("e000001", "Abcd-111")
    assert CLAVE_PUBLICA not in str(error.value) and "Abcd" not in str(error.value)


def test_guardar_cerrar_y_borrar_cada_quien_lo_suyo(sesiones, falso):
    registro = Registro(sesiones.supabase)
    _, uno = sesiones.entrar("e000001", "Abcd-111")
    _, dos = sesiones.entrar("e000002", "Efgh-222")
    registro.guardar_operacion(uno, {**leer_operacion(operacion(), {"EURUSD"}, ("15m",)), "perdida_usd": 10})
    (guardada,) = registro.operaciones(uno)
    assert registro.operaciones(dos) == []
    with pytest.raises(ErrorCuenta, match="no existe"):
        registro.cerrar(dos, guardada["id"], 1.12)
    assert registro.cerrar(uno, guardada["id"], 1.12)["resultado_r"] == pytest.approx(2.0)
    registro.borrar_operacion(dos, guardada["id"])
    registro.borrar_todo(dos)
    assert len(registro.operaciones(uno)) == 1
    registro.borrar_todo(uno)
    assert registro.operaciones(uno) == []


def test_en_una_venta_el_resultado_tiene_el_signo_correcto(sesiones):
    registro = Registro(sesiones.supabase)
    _, uno = sesiones.entrar("e000001", "Abcd-111")
    venta = leer_operacion(operacion(stop=1.11, objetivo=None), {"EURUSD"}, ("15m",))
    assert venta["direccion"] == "venta"
    registro.guardar_operacion(uno, {**venta, "perdida_usd": 10})
    identificador = registro.operaciones(uno)[0]["id"]
    assert registro.cerrar(uno, identificador, 1.08)["resultado_r"] == pytest.approx(2.0)
    assert registro.cerrar(uno, identificador, 1.11)["resultado_r"] == pytest.approx(-1.0)


@pytest.mark.parametrize("cambio", [
    {"saldo": 5000}, {"mercado": "OTRO"}, {"mercado": ["EURUSD"]}, {"temporalidad": "2m"}, {"entrada": 0},
    {"entrada": "1.1"}, {"stop": 1.10}, {"objetivo": float("inf")}, {"lote": -1}, {"motivo": "x" * 501},
])
def test_rechaza_operaciones_mal_formadas(cambio):
    with pytest.raises(ErrorCuenta) as error:
        leer_operacion(operacion(**cambio), {"EURUSD"}, ("15m",))
    assert error.value.estado == 400


def test_el_perfil_describe_lo_guardado_y_avisa_si_es_poco():
    fila = {"mercado": "EURUSD", "temporalidad": "15m", "direccion": "compra", "entrada": 10, "stop": 9,
            "objetivo": 13, "perdida_usd": 4, "motivo": "zona", "resultado_r": None}
    operaciones = [fila, {**fila, "resultado_r": 2}, {**fila, "resultado_r": -1, "motivo": "", "direccion": "venta"}]
    p = perfil.calcular(operaciones, [{"mercado": "BTCUSD"}])
    assert (p["operaciones"], p["abiertas"], p["cerradas"], p["preguntas"]) == (3, 1, 2, 1)
    assert (p["aciertos_pct"], p["r_media"], p["r_total"], p["relacion_mediana"]) == (50, 0.5, 1, 3)
    assert p["mercados"] == [["EURUSD", 3]] and (p["compras"], p["ventas"]) == (2, 1)
    assert "30" in p["aviso"] and p["con_motivo_pct"] == 67
    vacio = perfil.calcular([], [])
    assert vacio["operaciones"] == 0 and vacio["aciertos_pct"] is None and vacio["r_media"] is None


def test_sin_las_tablas_se_dice_que_falta_la_migracion():
    def sin_tabla(peticion):
        raise urllib.error.HTTPError(peticion.full_url, 404, "no", {}, None)

    with pytest.raises(ErrorCuenta, match="0003_perfil.sql") as fallo:
        Supabase(URL, CLAVE_PUBLICA, sin_tabla).leer("chats", "token")
    assert fallo.value.estado == 503


def test_la_sesion_recordada_sigue_tras_reiniciar_y_salir_la_olvida(falso, ahora, tmp_path):
    archivo = tmp_path / "sesiones.json"
    nuevas = lambda: Sesiones(Supabase(URL, CLAVE_PUBLICA, falso), lambda: ahora[0], Recordadas(archivo))
    recordada, _ = nuevas().entrar("e000001", "Abcd-111", recordar=True)
    otra, _ = nuevas().entrar("e000002", "Efgh-222")
    guardado = archivo.read_text(encoding="utf-8")
    assert recordada not in guardado and "Abcd" not in guardado and "tk-" not in guardado

    reiniciada = nuevas()
    assert reiniciada.de(recordada).usuario == "e000001" and reiniciada.de(otra) is None
    reiniciada.salir(recordada)
    assert nuevas().de(recordada) is None


def test_la_sesion_recordada_tambien_caduca(falso, ahora, tmp_path):
    nuevas = lambda: Sesiones(Supabase(URL, CLAVE_PUBLICA, falso), lambda: ahora[0], Recordadas(tmp_path / "s.json"))
    identificador, _ = nuevas().entrar("e000001", "Abcd-111", recordar=True)
    ahora[0] += DURACION
    assert nuevas().de(identificador) is None

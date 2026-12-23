"""Pruebas de las rutas de cuenta: sesión por cookie, guardar chats y operaciones y aislamiento entre personas."""

import json
import threading
import urllib.error
import urllib.request

import pytest

from nexa.chat.cupo import Cupo
from nexa.chat.modelo import Ajustes, Chat
from nexa.cuenta.supabase import Supabase
from nexa.servidor import api as servidor
from nexa.servidor.cuenta_api import Cuenta
from tests.chat.test_api import CONFIG, ORIGEN, ZONAS, Modelo
from tests.cuenta.falso import CLAVE_PUBLICA, URL, Falso
from tests.servidor.test_servidor import crear_velas


@pytest.fixture
def montar(tmp_path, monkeypatch):
    abiertos = []

    def montar(con_cuenta=True):
        monkeypatch.setattr(servidor.dibujos, "dibujar", lambda v, e: ZONAS)
        falso, modelo = Falso(), Modelo()
        chat = Chat(Ajustes.de(CONFIG), lambda n: "clave", Cupo(tmp_path / "cupo.json"), modelo)
        cuenta = Cuenta(Supabase(URL, CLAVE_PUBLICA, falso)) if con_cuenta else None
        web = servidor.crear(crear_velas()[0], 0, CONFIG, chat, cuenta)
        threading.Thread(target=web.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
        abiertos.append(web)
        return f"http://127.0.0.1:{web.server_address[1]}", falso, modelo

    yield montar
    for web in abiertos:
        web.shutdown()
        web.server_close()


def pedir(url, ruta, cuerpo=None, cookie=None, cabeceras=ORIGEN):
    cabeceras = {**(cabeceras if cuerpo is not None else {}), **({"Cookie": cookie} if cookie else {})}
    datos = None if cuerpo is None else json.dumps(cuerpo).encode()
    peticion = urllib.request.Request(url + ruta, data=datos, headers=cabeceras)
    try:
        with urllib.request.urlopen(peticion, timeout=5) as r:
            return r.status, json.loads(r.read()), r.headers.get("Set-Cookie")
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read()), error.headers.get("Set-Cookie")


def entrar(url, usuario="e000001", contrasena="Abcd-111"):
    estado, _, galleta = pedir(url, "/api/sesion", {"usuario": usuario, "contrasena": contrasena})
    assert estado == 200
    return galleta.split(";")[0]


PREGUNTA = {"mercado": "EURUSD", "temporalidad": "15m", "pregunta": "¿Qué ves?"}
OPERACION = {"mercado": "EURUSD", "temporalidad": "15m", "entrada": 1.2, "stop": 1.19, "objetivo": 1.23, "lote": 0.1}


def test_la_cookie_no_es_legible_por_la_pagina_ni_lleva_el_token(montar):
    url, _, _ = montar()
    assert pedir(url, "/api/sesion")[1] == {"activa": True, "usuario": None}
    estado, cuerpo, galleta = pedir(url, "/api/sesion", {"usuario": "e000001", "contrasena": "Abcd-111"})
    assert estado == 200 and "HttpOnly" in galleta and "SameSite=Strict" in galleta
    assert "tk-" not in galleta + json.dumps(cuerpo) and "rf-" not in galleta + json.dumps(cuerpo)
    assert pedir(url, "/api/sesion", cookie=galleta.split(";")[0])[1]["usuario"]["usuario"] == "e000001"


def test_sin_sesion_no_hay_chat_ni_datos_y_no_se_gasta_cupo(montar):
    url, _, modelo = montar()
    for ruta, cuerpo in (("/api/chat", PREGUNTA), ("/api/perfil", None), ("/api/operaciones", None),
                         ("/api/operaciones", OPERACION), ("/api/registro/borrar", {"confirmar": True})):
        estado, datos, _ = pedir(url, ruta, cuerpo, "nexa_sesion=inventada")
        assert (estado, datos["codigo"]) == (401, "sesion"), ruta
    assert modelo.enviados == []


def test_una_web_ajena_no_puede_iniciar_ni_usar_la_sesion(montar):
    url = montar()[0]
    cookie = entrar(url)
    ajeno = {"Origin": "https://atacante.example", "Content-Type": "application/json"}
    assert pedir(url, "/api/registro/borrar", {"confirmar": True}, cookie, ajeno)[0] == 403
    assert pedir(url, "/api/sesion", cookie=cookie, cabeceras={})[0] == 200
    peticion = urllib.request.Request(url + "/api/perfil", headers={"Cookie": cookie, "Host": "atacante.example"})
    with pytest.raises(urllib.error.HTTPError) as error:
        urllib.request.urlopen(peticion, timeout=5)
    assert error.value.code == 403


def test_el_chat_queda_guardado_y_si_supabase_falla_se_responde_igual(montar):
    url, falso, _ = montar()
    cookie = entrar(url)
    estado, datos, _ = pedir(url, "/api/chat", PREGUNTA, cookie)
    assert estado == 200 and datos["guardado"] is True
    (fila,) = falso.tablas["chats"]
    assert fila["usuario"] == "e000001" and fila["pregunta"] == "¿Qué ves?" and fila["respuesta"]["pasos"]
    falso.fallar = OSError("sin red")
    estado, datos, _ = pedir(url, "/api/chat", {**PREGUNTA, "pregunta": "¿Y ahora?"}, cookie)
    assert estado == 200 and datos["guardado"] is False and datos["pasos"]


def test_repetir_la_pregunta_no_gasta_cupo_y_es_solo_de_quien_la_hizo(montar):
    url, falso, modelo = montar()
    cookie, otra = entrar(url), entrar(url, "e000002", "Efgh-222")
    primera = pedir(url, "/api/chat", PREGUNTA, cookie)[1]
    repetida = pedir(url, "/api/chat", PREGUNTA, cookie)[1]
    assert repetida == {**primera, "en_cache": True} and len(modelo.enviados) == 1
    assert len(falso.tablas["chats"]) == 1  # Ya estaba en su registro.
    assert "en_cache" not in pedir(url, "/api/chat", PREGUNTA, otra)[1] and len(modelo.enviados) == 2


def test_guardar_cerrar_perfil_y_borrar(montar):
    url, falso, _ = montar()
    cookie, otra = entrar(url), entrar(url, "e000002", "Efgh-222")
    assert pedir(url, "/api/operaciones", {**OPERACION, "motivo": "rebote"}, cookie)[0] == 200
    (guardada,) = pedir(url, "/api/operaciones", cookie=cookie)[1]["operaciones"]
    assert guardada["direccion"] == "compra" and guardada["perdida_usd"] > 0 and guardada["visto"]["tendencia"]
    assert pedir(url, "/api/operaciones", cookie=otra)[1]["operaciones"] == []
    cerrar = {"id": guardada["id"], "salida": 1.22}
    assert pedir(url, "/api/operaciones/cerrar", cerrar, otra)[0] == 404
    assert pedir(url, "/api/operaciones/cerrar", cerrar, cookie)[0] == 200
    perfil = pedir(url, "/api/perfil", cookie=cookie)[1]
    assert (perfil["cerradas"], perfil["r_total"]) == (1, 2)
    assert pedir(url, "/api/registro/borrar", {}, cookie)[0] == 400
    assert pedir(url, "/api/registro/borrar", {"confirmar": True}, cookie)[0] == 200
    assert falso.tablas["operaciones"] == []


def test_salir_termina_la_sesion(montar):
    url, _, _ = montar()
    cookie = entrar(url)
    assert "Max-Age=0" in pedir(url, "/api/sesion/salir", {}, cookie)[2]
    assert pedir(url, "/api/perfil", cookie=cookie)[0] == 401


def test_sin_cuentas_configuradas_nexa_no_responde(montar):
    url, _, modelo = montar(con_cuenta=False)
    assert pedir(url, "/api/sesion")[1] == {"activa": False, "usuario": None}
    assert pedir(url, "/api/chat", PREGUNTA)[0] == 503 and modelo.enviados == []
    assert pedir(url, "/api/perfil")[0] == 503


def test_las_cuentas_solo_se_activan_con_las_dos_variables_de_env(tmp_path, monkeypatch):
    monkeypatch.setenv("SUPABASE_ANON_KEY", CLAVE_PUBLICA)  # Del sistema no vale.
    env = tmp_path / ".env"
    env.write_text(f"SUPABASE_URL={URL}\n", encoding="utf-8")
    assert Cuenta.de_env(env) is None
    env.write_text(f"SUPABASE_URL={URL}\nSUPABASE_ANON_KEY={CLAVE_PUBLICA}\n", encoding="utf-8")
    assert Cuenta.de_env(env) is not None
    env.write_text(f"SUPABASE_URL={URL}\nSUPABASE_ANON_KEY=sb_secret_x\n", encoding="utf-8")
    with pytest.raises(ValueError, match="pública"):
        Cuenta.de_env(env)


def test_solo_con_recordar_la_cookie_dura_mas_que_el_navegador(montar):
    url, _, _ = montar()
    datos = {"usuario": "e000001", "contrasena": "Abcd-111"}
    assert "Max-Age" not in pedir(url, "/api/sesion", datos)[2]
    assert "Max-Age=2592000" in pedir(url, "/api/sesion", {**datos, "recordar": True})[2]

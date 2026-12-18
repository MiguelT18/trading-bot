"""Pruebas del alta de usuarios de Zentora (scripts/alta_usuario.py), sin red."""

import json
import re

import pytest

from scripts import alta_usuario


def test_formato_del_usuario_y_la_contrasena():
    for _ in range(50):
        assert re.fullmatch(r"e\d{6}", alta_usuario.generar_usuario())
        assert re.fullmatch(r"[A-Za-z]{4}-\d{3}", alta_usuario.generar_contrasena())


def test_no_se_repiten():
    assert len({alta_usuario.generar_usuario() for _ in range(200)}) > 195
    assert len({alta_usuario.generar_contrasena() for _ in range(200)}) == 200


def test_correo_interno():
    assert alta_usuario.correo_interno("e136928") == "e136928@usuarios.zentora"


def test_sin_variables_no_hace_nada(tmp_path, monkeypatch):
    for clave in alta_usuario.VARIABLES:
        monkeypatch.delenv(clave, raising=False)
    (tmp_path / ".env").write_text("SUPABASE_URL=https://x.supabase.co\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="SUPABASE_SERVICE_ROLE_KEY"):
        alta_usuario.leer_entorno(tmp_path / ".env")


def test_lee_el_env(tmp_path, monkeypatch):
    for clave in alta_usuario.VARIABLES:
        monkeypatch.delenv(clave, raising=False)
    (tmp_path / ".env").write_text(
        'OTRA=1\nSUPABASE_URL="https://x.supabase.co"\nSUPABASE_SERVICE_ROLE_KEY=clave\n',
        encoding="utf-8",
    )
    assert alta_usuario.leer_entorno(tmp_path / ".env") == {
        "SUPABASE_URL": "https://x.supabase.co",
        "SUPABASE_SERVICE_ROLE_KEY": "clave",
    }


class RespuestaFalsa:
    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self):
        return b"{}"


def test_la_peticion_se_construye_bien(monkeypatch):
    enviadas = []

    def urlopen_falso(peticion, timeout):
        enviadas.append(peticion)
        return RespuestaFalsa()

    monkeypatch.setattr(alta_usuario.urllib.request, "urlopen", urlopen_falso)
    entorno = {"SUPABASE_URL": "https://x.supabase.co/", "SUPABASE_SERVICE_ROLE_KEY": "clave"}
    usuario, contrasena = alta_usuario.dar_de_alta("ana@correo.com", "Ana Pérez", entorno)

    (peticion,) = enviadas
    assert peticion.full_url == "https://x.supabase.co/auth/v1/admin/users"
    assert peticion.get_method() == "POST"
    assert peticion.get_header("Authorization") == "Bearer clave"
    cuerpo = json.loads(peticion.data)
    assert cuerpo["email"] == f"{usuario}@usuarios.zentora"
    assert cuerpo["password"] == contrasena
    assert cuerpo["email_confirm"] is True
    assert cuerpo["user_metadata"] == {
        "usuario": usuario, "nombre": "Ana Pérez", "correo": "ana@correo.com",
    }

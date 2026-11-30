"""Pruebas del mecanismo de contexto (scripts/contexto.py)."""

import os
import shutil
import subprocess

import pytest

from scripts import contexto


def escribir(raiz, ruta, texto, fecha=None):
    archivo = raiz / ruta
    archivo.parent.mkdir(parents=True, exist_ok=True)
    archivo.write_text(texto, encoding="utf-8")
    if fecha:
        os.utime(archivo, (fecha, fecha))


@pytest.fixture
def proyecto(tmp_path):
    escribir(tmp_path, "src/__init__.py", '"""El bot."""\n', fecha=1000)
    escribir(tmp_path, "src/api/__init__.py", '"""Cliente."""\n', fecha=1000)
    escribir(tmp_path, contexto.ARQUITECTURA, f"# A\n{contexto.INICIO}\n{contexto.FIN}\nfin\n")
    escribir(tmp_path, contexto.ESTADO, "# Estado\n", fecha=2000)
    return tmp_path


def test_genera_el_mapa_con_los_propositos(proyecto):
    assert contexto.actualizar(proyecto)
    documento = (proyecto / contexto.ARQUITECTURA).read_text(encoding="utf-8")
    assert "El bot." in documento
    assert "  api/" in documento
    assert documento.endswith("fin\n")


def test_actualizar_es_idempotente(proyecto):
    contexto.actualizar(proyecto)
    assert not contexto.actualizar(proyecto)
    assert contexto.problemas(proyecto) == []


def test_detecta_mapa_y_estado_desfasados(proyecto):
    contexto.actualizar(proyecto)
    escribir(proyecto, "src/api/cliente.py", '"""Nuevo."""\n', fecha=3000)
    mapa, estado = contexto.problemas(proyecto)
    assert "desfasado" in mapa
    assert "src/api/cliente.py" in estado


def test_actualizar_estado_resuelve_el_aviso(proyecto):
    escribir(proyecto, "src/api/cliente.py", "", fecha=3000)
    contexto.actualizar(proyecto)
    escribir(proyecto, contexto.ESTADO, "# Estado nuevo\n", fecha=4000)
    # Las carpetas conservan la fecha real de creación, pero no son candidatas.
    assert contexto.problemas(proyecto) == []


def test_el_hook_no_entra_en_bucle(proyecto):
    escribir(proyecto, "src/api/cliente.py", "", fecha=3000)
    assert contexto.hook(proyecto, {})
    assert contexto.hook(proyecto, {"stop_hook_active": True}) == []


@pytest.mark.skipif(shutil.which("git") is None, reason="requiere git")
def test_el_commit_exige_el_estado(proyecto):
    contexto.actualizar(proyecto)
    subprocess.run(["git", "init", "-q"], cwd=proyecto, check=True)
    subprocess.run(["git", "add", "src", contexto.ARQUITECTURA], cwd=proyecto, check=True)
    assert any(contexto.ESTADO in p for p in contexto.problemas_commit(proyecto))
    subprocess.run(["git", "add", contexto.ESTADO], cwd=proyecto, check=True)
    assert contexto.problemas_commit(proyecto) == []

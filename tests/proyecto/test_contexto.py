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
    escribir(tmp_path, "nexa/__init__.py", '"""El bot."""\n', fecha=1000)
    escribir(tmp_path, "nexa/api/__init__.py", '"""Cliente."""\n', fecha=1000)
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
    escribir(proyecto, "nexa/api/cliente.py", '"""Nuevo."""\n', fecha=3000)
    mapa, estado = contexto.problemas(proyecto)
    assert "desfasado" in mapa
    assert "nexa/api/cliente.py" in estado


def test_actualizar_estado_resuelve_el_aviso(proyecto):
    escribir(proyecto, "nexa/api/cliente.py", "", fecha=3000)
    contexto.actualizar(proyecto)
    escribir(proyecto, contexto.ESTADO, "# Estado nuevo\n", fecha=4000)
    # Las carpetas conservan la fecha real de creación, pero no son candidatas.
    assert contexto.problemas(proyecto) == []


def test_el_hook_no_entra_en_bucle(proyecto):
    escribir(proyecto, "nexa/api/cliente.py", "", fecha=3000)
    assert contexto.hook(proyecto, {})
    assert contexto.hook(proyecto, {"stop_hook_active": True}) == []


@pytest.mark.skipif(shutil.which("git") is None, reason="requiere git")
def test_el_commit_exige_el_estado(proyecto):
    contexto.actualizar(proyecto)
    subprocess.run(["git", "init", "-q"], cwd=proyecto, check=True)
    subprocess.run(["git", "add", "nexa", contexto.ARQUITECTURA], cwd=proyecto, check=True)
    assert any(contexto.ESTADO in p for p in contexto.problemas_commit(proyecto))
    subprocess.run(["git", "add", contexto.ESTADO], cwd=proyecto, check=True)
    assert contexto.problemas_commit(proyecto) == []


def git(raiz, *argumentos):
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.hooksPath=", *argumentos],
        cwd=raiz, check=True, capture_output=True,
    )


@pytest.mark.skipif(shutil.which("git") is None, reason="requiere git")
def test_el_hook_avisa_de_cambios_sin_confirmar(proyecto):
    contexto.actualizar(proyecto)
    escribir(proyecto, ".gitignore", "datos/\n")
    escribir(proyecto, "datos/velas.csv", "x\n")
    git(proyecto, "init", "-q")
    git(proyecto, "add", ".")
    git(proyecto, "commit", "-q", "-m", "inicio")
    assert contexto.hook(proyecto, {}) == []  # lo ignorado no cuenta
    escribir(proyecto, "notas.md", "nuevo\n")
    problemas = contexto.hook(proyecto, {})
    assert any("sin confirmar" in p and "notas.md" in p for p in problemas)
    assert contexto.hook(proyecto, {"stop_hook_active": True}) == []


@pytest.mark.skipif(shutil.which("git") is None, reason="requiere git")
def test_el_hook_avisa_de_commits_sin_subir(proyecto, tmp_path_factory):
    contexto.actualizar(proyecto)
    remoto = tmp_path_factory.mktemp("remoto")
    git(remoto, "init", "-q", "--bare")
    git(proyecto, "init", "-q", "-b", "main")
    git(proyecto, "add", ".")
    git(proyecto, "commit", "-q", "-m", "inicio")
    git(proyecto, "remote", "add", "origin", str(remoto))
    git(proyecto, "push", "-q", "-u", "origin", "main")
    assert contexto.problemas_al_terminar(proyecto) == []
    escribir(proyecto, "notas.md", "nuevo\n")
    git(proyecto, "add", "notas.md")
    git(proyecto, "commit", "-q", "-m", "otro")
    assert any("sin subir" in p for p in contexto.problemas_al_terminar(proyecto))
